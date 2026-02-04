"""
## 多 API 整合的自动视频生成器 (v5)

整合多个 API 服务：
- NVIDIA API: 文本生成 (deepseek-v3.2)
- TTS API: 语音合成 (CosyVoice)
- FlowAPI: 图像生成 (gemini-3.0-pro)

简化版界面，专注于主题生成视频功能。
"""

import os
import sys
import re
import json
import time
import pathlib

import gradio as gr
from moviepy.editor import AudioFileClip, ImageClip, concatenate_videoclips
from PIL import Image, ImageDraw, ImageFont
import tqdm

# 导入多 API 工具模块
from multi_api_utils import NvidiaLLM, CosyVoiceTTS, FlowAPIImage, _root_dir

# 导入通用工具
from common_utils import get_savepath, get_relpath, get_abspath


# ============================================================
# 全局变量和配置
# ============================================================

# 默认模板
DEFAULT_STORY_TEMPLATE = """内容：```{}```

请根据以上代码块的内容生成口语风格的文案；前面部分讲解内容核心，后半部分讲案例故事，语言风趣幽默；整个文案限制在200字以内。

注意：仅输出文案内容，不用输出其他信息。"""

DEFAULT_IMAGE_PROMPT = "图像内容：{} 图像风格：电影风格，写实主义，环境简单，没有文字"

# 图像尺寸选项
IMAGE_SIZES = [
    "1280x720/高清横版",
    "1920x1080/全高清横版", 
    "720x1280/高清竖版",
    "1080x1920/全高清竖版",
    "1024x1024/正方形",
]

# 字体选项
FONT_CHOICES = []
fonts_dir = pathlib.Path(_root_dir).joinpath("static", "fonts")
if fonts_dir.exists():
    FONT_CHOICES = [f'{w.name}+{s}' for w in sorted(fonts_dir.glob('*')) for s in [-1, 24, 32, 40, 0]]
if not FONT_CHOICES:
    FONT_CHOICES = ['msyh.ttc+-1', 'msyh.ttc+32', 'msyh.ttc+40']

# TTS 语音选项
TTS_VOICES = ['alloy', '女声', '男声']

# 图像模型选项
IMAGE_MODELS = FlowAPIImage.get_models()


# ============================================================
# 核心功能函数
# ============================================================

def split_text(text: str, max_length: int = 47) -> list:
    """
    智能分句
    
    Args:
        text: 输入文本
        max_length: 最大句子长度
        
    Returns:
        分句后的列表
    """
    if len(text) <= max_length:
        return [text]
    
    # 按标点分句
    sentences = re.split(r'([\n。？?！!；;…])', text)
    
    result = []
    for i in range(0, len(sentences) - 1, 2):
        if i + 1 < len(sentences):
            sentence = sentences[i] + sentences[i + 1]
            if sentence.strip():
                result.append(sentence.strip())
    
    if len(sentences) % 2 == 1 and sentences[-1].strip():
        result.append(sentences[-1].strip())
    
    # 处理过长的句子
    final_result = []
    for sentence in result:
        if len(sentence) <= max_length:
            final_result.append(sentence)
        else:
            # 按逗号等切分
            sub_sentences = re.split(r'([：:，,—])', sentence)
            current = ""
            for j, sub in enumerate(sub_sentences):
                if len(current) + len(sub) <= max_length:
                    current += sub
                else:
                    if current.strip():
                        final_result.append(current.strip())
                    current = sub
            if current.strip():
                final_result.append(current.strip())
    
    return [s for s in final_result if s.strip()]


def add_subtitle_to_image(text: str, 
                          image_path: str, 
                          font: str = "msyh.ttc+32",
                          output_path: str = None) -> str:
    """
    为图像添加字幕
    
    Args:
        text: 字幕文本
        image_path: 图像路径
        font: 字体设置
        output_path: 输出路径
        
    Returns:
        处理后的图像路径
    """
    img = Image.open(image_path)
    width, height = img.size
    d = ImageDraw.Draw(img)
    
    font_name, font_size = font.split('+')
    if font_size == '-1':
        font_size = width // 32
    font_size = int(font_size)
    
    if font_size > 0:
        # 加载字体
        font_path = f"C:/Windows/Fonts/{font_name}"
        if not os.path.isfile(font_path):
            font_path = os.path.join(_root_dir, f'static/fonts/{font_name}')
        
        try:
            font_file = ImageFont.truetype(font_path, font_size)
        except:
            font_file = ImageFont.load_default()
        
        # 处理文本换行
        display_text = re.sub(r'(\W*.{1,24}\W+|\w{12,24})', r'\1\n', text)
        
        # 计算文本位置
        bbox = d.textbbox((0, 0), display_text, font=font_file)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        x = (width - text_w) * 0.5
        y = (height - text_h) * 0.85
        
        # 绘制描边
        for dx in [-2, -1, 0, 1, 2]:
            for dy in [-2, -1, 0, 1, 2]:
                if dx != 0 or dy != 0:
                    d.text((x + dx, y + dy), display_text, font=font_file, fill=(0, 0, 0))
        
        # 绘制文本
        d.text((x, y), display_text, font=font_file, fill=(255, 255, 255))
    
    output_path = output_path or image_path
    img.save(output_path)
    return output_path


def generate_story(topic: str, 
                   template: str,
                   llm_model: str,
                   code_name: str,
                   request: gr.Request = None) -> str:
    """
    使用 NVIDIA LLM 生成故事
    """
    if request:
        code_name = f'{request.username}/{code_name}'
    
    # 检查是否已有故事文件
    story_file = get_savepath(code_name, 'story.txt', mkdir_ok=True)
    if os.path.isfile(story_file):
        with open(story_file, 'r', encoding='utf-8') as f:
            return f.read()
    
    # 调用 LLM 生成
    llm = NvidiaLLM(model=llm_model)
    prompt = template.format(topic) if '{}' in template else f"{template}\n主题: {topic}"
    
    story = llm.chat(prompt)
    
    if story:
        with open(story_file, 'w', encoding='utf-8') as f:
            f.write(story)
        return story
    else:
        return f"生成失败，请检查 NVIDIA API 配置。主题: {topic}"


def synthesize_audio(text: str,
                     voice: str,
                     speed: float,
                     save_path: str) -> str:
    """
    使用 CosyVoice TTS 合成语音
    """
    tts = CosyVoiceTTS()
    return tts.synthesize(text, voice, speed, save_path)


def generate_image(text: str,
                   prompt_template: str,
                   model: str,
                   save_path: str) -> str:
    """
    使用 FlowAPI 生成图像
    """
    img_gen = FlowAPIImage(model=model)
    prompt = prompt_template.format(text) if '{}' in prompt_template else f"{prompt_template} {text}"
    return img_gen.generate(prompt, save_path=save_path)


def create_video(resources: list, code_name: str) -> str:
    """
    将资源合成为视频
    """
    video_file = get_savepath(code_name, 'video.mp4', mkdir_ok=False)
    
    clips = []
    for res in tqdm.tqdm(resources, desc="合成视频"):
        try:
            audio_path = get_abspath(code_name, res['audio'])
            image_path = get_abspath(code_name, res['image'])
            
            audio = AudioFileClip(audio_path)
            image = ImageClip(image_path).set_duration(audio.duration)
            video = image.set_audio(audio)
            clips.append(video)
        except Exception as e:
            print(f"跳过损坏的资源: {res}, 错误: {e}")
            continue
    
    if clips:
        final_video = concatenate_videoclips(clips, method="compose")
        final_video.write_videofile(video_file, fps=4)
        return video_file
    else:
        return None


# ============================================================
# WebUI 回调函数
# ============================================================

def on_generate_click(topic: str,
                      template: str,
                      image_prompt: str,
                      llm_model: str,
                      image_model: str,
                      voice: str,
                      speed: float,
                      size: str,
                      font: str,
                      code_name: str,
                      request: gr.Request = None):
    """
    一键生成视频的主流程
    """
    if not topic:
        yield "请输入主题", None, []
        return
    
    if not code_name:
        code_name = time.strftime('%Y-%m-%d_%H.%M.%S')
    
    if request:
        full_code_name = f'{request.username}/{code_name}'
    else:
        full_code_name = code_name
    
    # 初始化资源列表
    resources = []
    
    # 步骤1: 生成故事
    yield "正在生成故事...", None, resources
    
    story = generate_story(topic, template, llm_model, code_name, request)
    yield f"故事生成完成:\n\n{story}", None, resources
    
    # 步骤2: 分句
    sentences = split_text(story)
    yield f"分句完成，共 {len(sentences)} 句:\n\n{chr(10).join(sentences)}", None, resources
    
    # 保存分句文本
    text_dir = get_savepath(full_code_name, 'text', mkdir_ok=True)
    for i, text in enumerate(sentences):
        text_path = f'{text_dir}/text_{i + 100}.txt'
        with open(text_path, 'w', encoding='utf-8') as f:
            f.write(text)
    
    # 步骤3: 生成语音
    audio_dir = get_savepath(full_code_name, 'audio', mkdir_ok=True)
    image_dir = get_savepath(full_code_name, 'image', mkdir_ok=True)
    resource_dir = get_savepath(full_code_name, 'resource', mkdir_ok=True)
    
    tts = CosyVoiceTTS()
    img_gen = FlowAPIImage(model=image_model)
    
    for i, text in enumerate(sentences):
        yield f"处理第 {i+1}/{len(sentences)} 句: {text[:30]}...", None, resources
        
        # 生成语音
        audio_path = f'{audio_dir}/audio_{i + 100}.mp3'
        if not os.path.exists(audio_path):
            tts.synthesize(text, voice, speed, audio_path)
        
        # 生成图像
        image_path = f'{image_dir}/image_{i + 100}.png'
        if not os.path.exists(image_path):
            prompt = image_prompt.format(text) if '{}' in image_prompt else f"{image_prompt} {text}"
            result = img_gen.generate(prompt, save_path=image_path)
            if result:
                # 添加字幕
                add_subtitle_to_image(text, image_path, font, image_path)
        
        # 创建资源记录
        res = {
            'index': i,
            'text': text,
            'prompt': image_prompt,
            'audio': f'audio/audio_{i + 100}.mp3',
            'image': f'image/image_{i + 100}.png'
        }
        
        res_path = f'{resource_dir}/resource_{i + 100}.json'
        with open(res_path, 'w', encoding='utf-8') as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        
        res['resource'] = f'resource/resource_{i + 100}.json'
        resources.append(res)
        
        yield f"第 {i+1}/{len(sentences)} 句处理完成", None, resources
    
    # 步骤4: 生成视频
    yield "正在合成视频...", None, resources
    
    video_path = create_video(resources, full_code_name)
    
    if video_path:
        yield f"视频生成完成！\n\n故事:\n{story}", video_path, resources
    else:
        yield f"视频生成失败\n\n故事:\n{story}", None, resources


def on_test_llm_click(topic: str, template: str, llm_model: str):
    """测试 LLM"""
    if not topic:
        return "请输入主题"
    
    llm = NvidiaLLM(model=llm_model)
    prompt = template.format(topic) if '{}' in template else f"{template}\n主题: {topic}"
    result = llm.chat(prompt, max_tokens=500)
    return result or "生成失败，请检查 API 配置"


def on_test_tts_click(text: str, voice: str, speed: float):
    """测试 TTS"""
    if not text:
        return None
    
    import tempfile
    save_path = tempfile.NamedTemporaryFile(prefix='test-tts-', suffix='.mp3', delete=False).name
    
    tts = CosyVoiceTTS()
    result = tts.synthesize(text, voice, speed, save_path)
    return result


def on_test_image_click(text: str, prompt_template: str, model: str):
    """测试图像生成"""
    if not text:
        return None
    
    import tempfile
    save_path = tempfile.NamedTemporaryFile(prefix='test-img-', suffix='.png', delete=False).name
    
    img_gen = FlowAPIImage(model=model)
    prompt = prompt_template.format(text) if '{}' in prompt_template else f"{prompt_template} {text}"
    result = img_gen.generate(prompt, save_path=save_path)
    return result


def load_username(request: gr.Request):
    """加载用户名"""
    return request.username if request else "guest"


# ============================================================
# WebUI 界面
# ============================================================

with gr.Blocks(title="智动视频 - 多API版", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 🎬 智动视频 - 多API整合版")
    gr.Markdown("使用 NVIDIA LLM + CosyVoice TTS + FlowAPI 图像生成")
    
    with gr.Row():
        username = gr.Textbox(value="", label="用户名", interactive=False, scale=1)
        demo.load(load_username, inputs=None, outputs=[username])
        
        code_name_input = gr.Textbox(
            label="项目代号", 
            placeholder="可留空自动生成",
            value="",
            scale=2
        )
    
    with gr.Tabs():
        # ========== 主生成界面 ==========
        with gr.TabItem("🚀 视频生成"):
            with gr.Row():
                with gr.Column(scale=1):
                    gr.Markdown("### 📝 文本设置")
                    topic_input = gr.Textbox(
                        label="主题",
                        placeholder="输入视频主题，如：守株待兔",
                        lines=2
                    )
                    template_input = gr.Textbox(
                        label="提示词模板",
                        value=DEFAULT_STORY_TEMPLATE,
                        lines=4
                    )
                    llm_model_input = gr.Textbox(
                        label="LLM模型",
                        value=os.getenv('LLM_MODEL', 'deepseek-ai/deepseek-v3.2')
                    )
                    
                    gr.Markdown("### 🎨 图像设置")
                    image_prompt_input = gr.Textbox(
                        label="图像提示词模板",
                        value=DEFAULT_IMAGE_PROMPT,
                        lines=2
                    )
                    image_model_input = gr.Dropdown(
                        choices=IMAGE_MODELS,
                        value='gemini-3.0-pro-image-landscape',
                        label="图像模型"
                    )
                    with gr.Row():
                        size_input = gr.Dropdown(
                            choices=IMAGE_SIZES,
                            value="1280x720/高清横版",
                            label="图像尺寸"
                        )
                        font_input = gr.Dropdown(
                            choices=FONT_CHOICES,
                            value="msyh.ttc+-1",
                            label="字幕字体"
                        )
                    
                    gr.Markdown("### 🔊 语音设置")
                    with gr.Row():
                        voice_input = gr.Dropdown(
                            choices=TTS_VOICES,
                            value='alloy',
                            label="语音类型"
                        )
                        speed_input = gr.Slider(
                            minimum=0.5,
                            maximum=2.0,
                            value=1.0,
                            step=0.1,
                            label="语速"
                        )
                    
                    generate_btn = gr.Button("🚀 一键生成视频", variant="primary", size="lg")
                
                with gr.Column(scale=1):
                    gr.Markdown("### 📺 输出")
                    status_output = gr.Textbox(
                        label="状态",
                        lines=10,
                        interactive=False
                    )
                    video_output = gr.Video(label="生成的视频")
                    resources_output = gr.JSON(label="资源列表", visible=False)
            
            generate_btn.click(
                on_generate_click,
                inputs=[
                    topic_input, template_input, image_prompt_input,
                    llm_model_input, image_model_input,
                    voice_input, speed_input, size_input, font_input,
                    code_name_input
                ],
                outputs=[status_output, video_output, resources_output]
            )
        
        # ========== 测试界面 ==========
        with gr.TabItem("🧪 组件测试"):
            gr.Markdown("### 测试各个 API 组件")
            
            with gr.Row():
                with gr.Column():
                    gr.Markdown("#### 1. LLM 文本生成测试")
                    test_topic = gr.Textbox(label="测试主题", value="守株待兔")
                    test_template = gr.Textbox(label="测试模板", value=DEFAULT_STORY_TEMPLATE, lines=3)
                    test_llm_model = gr.Textbox(label="模型", value=os.getenv('LLM_MODEL', 'deepseek-ai/deepseek-v3.2'))
                    test_llm_btn = gr.Button("测试 LLM")
                    test_llm_output = gr.Textbox(label="LLM 输出", lines=5)
                    
                    test_llm_btn.click(
                        on_test_llm_click,
                        inputs=[test_topic, test_template, test_llm_model],
                        outputs=[test_llm_output]
                    )
                
                with gr.Column():
                    gr.Markdown("#### 2. TTS 语音合成测试")
                    test_tts_text = gr.Textbox(label="测试文本", value="欢迎使用智动视频系统")
                    test_tts_voice = gr.Dropdown(choices=TTS_VOICES, value='alloy', label="语音")
                    test_tts_speed = gr.Slider(minimum=0.5, maximum=2.0, value=1.0, label="语速")
                    test_tts_btn = gr.Button("测试 TTS")
                    test_tts_output = gr.Audio(label="TTS 输出", type='filepath')
                    
                    test_tts_btn.click(
                        on_test_tts_click,
                        inputs=[test_tts_text, test_tts_voice, test_tts_speed],
                        outputs=[test_tts_output]
                    )
                
                with gr.Column():
                    gr.Markdown("#### 3. 图像生成测试")
                    test_img_text = gr.Textbox(label="测试内容", value="一只可爱的熊猫在竹林中")
                    test_img_prompt = gr.Textbox(label="提示词模板", value=DEFAULT_IMAGE_PROMPT)
                    test_img_model = gr.Dropdown(choices=IMAGE_MODELS, value='gemini-3.0-pro-image-landscape', label="模型")
                    test_img_btn = gr.Button("测试图像生成")
                    test_img_output = gr.Image(label="图像输出", type='filepath')
                    
                    test_img_btn.click(
                        on_test_image_click,
                        inputs=[test_img_text, test_img_prompt, test_img_model],
                        outputs=[test_img_output]
                    )
        
        # ========== 配置信息 ==========
        with gr.TabItem("⚙️ 配置信息"):
            gr.Markdown("### 当前 API 配置")
            
            config_info = f"""
#### NVIDIA LLM 配置
- Base URL: `{os.getenv('NVIDIA_BASE_URL', '未设置')}`
- Model: `{os.getenv('LLM_MODEL', '未设置')}`
- API Key: `{'已设置' if os.getenv('NVIDIA_API_KEY') else '未设置'}`

#### TTS 配置
- Base URL: `{os.getenv('TTS_BASE_URL', '未设置')}`
- Model: `{os.getenv('TTS_MODEL', '未设置')}`

#### FlowAPI 配置
- Base URL: `{os.getenv('FLOWAPI_BASE_URL', '未设置')}`
- API Key: `{'已设置' if os.getenv('FLOWAPI_API_KEY') else '未设置'}`

#### 配置文件位置
- `config.env` (项目根目录)
"""
            gr.Markdown(config_info)
            
            gr.Markdown("### 可用模型")
            gr.Markdown(f"**图像模型**: {', '.join(IMAGE_MODELS)}")
            gr.Markdown(f"**TTS 语音**: {', '.join(TTS_VOICES)}")


# ============================================================
# 主入口
# ============================================================

if __name__ == "__main__":
    demo.queue(max_size=100).launch(
        server_name="127.0.0.1",
        server_port=8000,
        inbrowser=True,
        share=False,
        quiet=True
    )