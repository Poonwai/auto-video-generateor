"""
多 API 统一调用模块

整合多个 API 服务：
- NVIDIA API: 文本生成 (LLM)
- TTS API: 语音合成 (CosyVoice)
- FlowAPI: 图像/视频生成

配置项在 config.env 中设置。
"""

import os
import sys
import json
import time
import base64
import logging
import requests
from typing import Optional, Generator, List, Dict, Any
from dotenv import load_dotenv

# 解决 Windows 命令行编码问题
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

# 加载环境变量
_root_dir = os.path.dirname(os.path.dirname(__file__))
_env_file = os.path.join(_root_dir, 'config.env')

if os.path.exists(_env_file):
    load_dotenv(_env_file)
elif os.path.exists('.env'):
    load_dotenv('.env')

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ============================================================
# NVIDIA LLM 文本生成
# ============================================================

class NvidiaLLM:
    """
    NVIDIA API 文本生成类
    
    使用 NVIDIA 的 OpenAI 兼容 API 进行文本生成。
    支持的模型: deepseek-ai/deepseek-v3.2 等
    """
    
    def __init__(self, 
                 base_url: str = None, 
                 api_key: str = None,
                 model: str = None):
        """
        初始化 NVIDIA LLM 客户端
        
        Args:
            base_url: API 基础地址，默认从环境变量读取
            api_key: API 密钥，默认从环境变量读取
            model: 模型名称，默认从环境变量读取
        """
        self.base_url = base_url or os.getenv('NVIDIA_BASE_URL', 'https://integrate.api.nvidia.com/v1')
        self.api_key = api_key or os.getenv('NVIDIA_API_KEY', '')
        self.model = model or os.getenv('LLM_MODEL', 'deepseek-ai/deepseek-v3.2')
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
    
    def chat(self, 
             prompt: str, 
             max_tokens: int = 2000, 
             temperature: float = 0.7,
             max_retries: int = 3,
             retry_delay: float = 2.0) -> Optional[str]:
        """
        调用 LLM 进行对话生成
        
        Args:
            prompt: 用户输入的提示词
            max_tokens: 最大生成 token 数
            temperature: 温度参数
            max_retries: 最大重试次数
            retry_delay: 重试间隔(秒)
            
        Returns:
            生成的文本内容，失败返回 None
        """
        url = f"{self.base_url}/chat/completions"
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature
        }
        
        for attempt in range(max_retries):
            try:
                response = requests.post(url, headers=self.headers, json=payload, timeout=120)
                response.raise_for_status()
                
                data = response.json()
                content = data.get('choices', [{}])[0].get('message', {}).get('content', '')
                
                # 移除 think 标签内容（如果有）
                import re
                content = re.sub(r'<think>.*?</think>\s*', '', content, flags=re.DOTALL)
                
                logger.info(f"[NvidiaLLM] 生成成功，长度: {len(content)}")
                return content
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"[NvidiaLLM] 请求失败 (尝试 {attempt + 1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
            except Exception as e:
                logger.error(f"[NvidiaLLM] 解析失败: {e}")
                return None
        
        logger.error(f"[NvidiaLLM] 已达最大重试次数")
        return None
    
    def generate_story(self, topic: str, template: str = "{}") -> Optional[str]:
        """
        根据主题生成故事
        
        Args:
            topic: 故事主题
            template: 提示词模板，{} 会被替换为主题
            
        Returns:
            生成的故事文本
        """
        prompt = template.format(topic) if '{}' in template else f"{template}\n主题: {topic}"
        return self.chat(prompt)


# ============================================================
# CosyVoice TTS 语音合成
# ============================================================

class CosyVoiceTTS:
    """
    CosyVoice TTS 语音合成类
    
    使用 OpenAI 兼容的 TTS API 进行语音合成。
    端点: POST /v1/audio/speech
    """
    
    # 预定义的语音列表
    VOICES = {
        'alloy': 'alloy',
        '女声': '女声',
        '男声': '男声',
    }
    
    def __init__(self,
                 base_url: str = None,
                 model: str = None):
        """
        初始化 TTS 客户端
        
        Args:
            base_url: API 基础地址，默认从环境变量读取
            model: 模型名称，默认从环境变量读取
        """
        self.base_url = base_url or os.getenv('TTS_BASE_URL', 'http://192.168.0.7:8016/v1')
        self.model = model or os.getenv('TTS_MODEL', 'CosyVoice2-0.5B')
        
        self.headers = {
            'Content-Type': 'application/json'
        }
    
    def synthesize(self,
                   text: str,
                   voice: str = 'alloy',
                   speed: float = 1.0,
                   save_path: str = None) -> Optional[str]:
        """
        将文本合成为语音
        
        Args:
            text: 要合成的文本
            voice: 语音类型 (alloy/女声/男声)
            speed: 语速
            save_path: 保存路径，如果为 None 则自动生成临时文件
            
        Returns:
            音频文件路径，失败返回 None
        """
        url = f"{self.base_url}/audio/speech"
        
        payload = {
            "model": self.model,
            "input": text,
            "voice": voice,
            "speed": speed
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=60)
            response.raise_for_status()
            
            # 保存音频文件
            if save_path is None:
                import tempfile
                save_path = tempfile.NamedTemporaryFile(prefix='tts-', suffix='.mp3', delete=False).name
            
            with open(save_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"[CosyVoiceTTS] 合成成功: {save_path}")
            return save_path
            
        except requests.exceptions.RequestException as e:
            logger.error(f"[CosyVoiceTTS] 请求失败: {e}")
            return None
        except Exception as e:
            logger.error(f"[CosyVoiceTTS] 保存失败: {e}")
            return None
    
    def synthesize_batch(self,
                         texts: List[str],
                         voice: str = 'alloy',
                         speed: float = 1.0,
                         output_dir: str = None) -> Generator[str, None, None]:
        """
        批量合成语音
        
        Args:
            texts: 文本列表
            voice: 语音类型
            speed: 语速
            output_dir: 输出目录
            
        Yields:
            生成的音频文件路径
        """
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        for i, text in enumerate(texts):
            if not text or not text.strip():
                continue
                
            if output_dir:
                save_path = os.path.join(output_dir, f'audio_{i + 100}.mp3')
            else:
                save_path = None
            
            audio_path = self.synthesize(text, voice, speed, save_path)
            if audio_path:
                yield audio_path
    
    @classmethod
    def get_voices(cls) -> List[str]:
        """获取可用语音列表"""
        return list(cls.VOICES.keys())


# ============================================================
# FlowAPI 图像生成
# ============================================================

class FlowAPIImage:
    """
    FlowAPI 图像生成类
    
    使用 FlowAPI 进行图像生成。
    需要开启流式模式。
    """
    
    # 预定义的图像模型
    IMAGE_MODELS = [
        'gemini-2.5-flash-image-landscape',
        'gemini-2.5-flash-image-portrait',
        'gemini-3.0-pro-image-landscape',
        'gemini-3.0-pro-image-portrait',
        'gemini-3.0-pro-image-square',
    ]
    
    def __init__(self,
                 base_url: str = None,
                 api_key: str = None,
                 model: str = None):
        """
        初始化 FlowAPI 客户端
        
        Args:
            base_url: API 基础地址
            api_key: API 密钥
            model: 默认图像模型
        """
        self.base_url = base_url or os.getenv('FLOWAPI_BASE_URL', 'http://38.165.40.233:38000')
        self.api_key = api_key or os.getenv('FLOWAPI_API_KEY', '')
        self.model = model or 'gemini-3.0-pro-image-landscape'
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
    
    def generate(self,
                 prompt: str,
                 model: str = None,
                 save_path: str = None) -> Optional[str]:
        """
        生成图像
        
        Args:
            prompt: 图像描述提示词
            model: 模型名称，默认使用初始化时的模型
            save_path: 保存路径
            
        Returns:
            图像文件路径，失败返回 None
        """
        url = f"{self.base_url}/v1/chat/completions"
        model = model or self.model
        
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True  # 必须开启流式模式
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=payload, stream=True, timeout=120)
            response.raise_for_status()
            
            # 解析流式响应，提取图像数据
            image_data = None
            full_content = ""
            
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        json_str = line_str[6:]  # 移除 "data: " 前缀
                        if json_str.strip() == '[DONE]':
                            break
                        try:
                            chunk = json.loads(json_str)
                            delta = chunk.get('choices', [{}])[0].get('delta', {})
                            content = delta.get('content', '')
                            full_content += content
                        except json.JSONDecodeError:
                            continue
            
            # 尝试从响应中提取 base64 图像数据
            # FlowAPI 可能返回 base64 编码的图像或 URL
            if full_content:
                # 检查是否包含 base64 图像数据
                import re
                base64_match = re.search(r'data:image/\w+;base64,([A-Za-z0-9+/=]+)', full_content)
                if base64_match:
                    image_data = base64.b64decode(base64_match.group(1))
                else:
                    # 检查是否包含图像 URL（按优先级尝试多种模式）
                    img_url = None
                    
                    # 模式1: Markdown 图片语法 ![...](url)
                    md_match = re.search(r'!\[.*?\]\((https?://[^\s\)]+)\)', full_content)
                    if md_match:
                        img_url = md_match.group(1)
                    
                    # 模式2: Google Cloud Storage URL（不带扩展名）
                    if not img_url:
                        gcs_match = re.search(r'(https://storage\.googleapis\.com/[^\s<>"\']+)', full_content)
                        if gcs_match:
                            img_url = gcs_match.group(1)
                    
                    # 模式3: 普通图像 URL（带扩展名）
                    if not img_url:
                        url_match = re.search(r'(https?://[^\s<>"\']+\.(?:png|jpg|jpeg|gif|webp))', full_content)
                        if url_match:
                            img_url = url_match.group(1)
                    
                    # 模式4: 任意 https URL（最后尝试）
                    if not img_url:
                        any_url_match = re.search(r'(https://[^\s<>"\']+/image/[^\s<>"\']+)', full_content)
                        if any_url_match:
                            img_url = any_url_match.group(1)
                    
                    if img_url:
                        try:
                            img_response = requests.get(img_url, timeout=30)
                            if img_response.status_code == 200:
                                image_data = img_response.content
                            else:
                                logger.warning(f"[FlowAPIImage] 图像下载失败: HTTP {img_response.status_code}")
                        except Exception as e:
                            logger.warning(f"[FlowAPIImage] 图像下载错误: {e}")
            
            if image_data:
                if save_path is None:
                    import tempfile
                    save_path = tempfile.NamedTemporaryFile(prefix='img-', suffix='.png', delete=False).name
                
                with open(save_path, 'wb') as f:
                    f.write(image_data)
                
                logger.info(f"[FlowAPIImage] 生成成功: {save_path}")
                return save_path
            else:
                logger.warning(f"[FlowAPIImage] 无法提取图像数据: {full_content[:200]}")
                return None
            
        except requests.exceptions.RequestException as e:
            logger.error(f"[FlowAPIImage] 请求失败: {e}")
            return None
        except Exception as e:
            logger.error(f"[FlowAPIImage] 处理失败: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def generate_batch(self,
                       prompts: List[str],
                       model: str = None,
                       output_dir: str = None) -> Generator[str, None, None]:
        """
        批量生成图像
        
        Args:
            prompts: 提示词列表
            model: 模型名称
            output_dir: 输出目录
            
        Yields:
            生成的图像文件路径
        """
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
        
        for i, prompt in enumerate(prompts):
            if not prompt or not prompt.strip():
                continue
            
            if output_dir:
                save_path = os.path.join(output_dir, f'image_{i + 100}.png')
            else:
                save_path = None
            
            image_path = self.generate(prompt, model, save_path)
            if image_path:
                yield image_path
            else:
                # 如果生成失败，创建占位图像
                yield self._create_placeholder_image(prompt, save_path)
    
    def _create_placeholder_image(self, text: str, save_path: str = None) -> str:
        """创建占位图像（当 API 生成失败时使用）"""
        from PIL import Image, ImageDraw, ImageFont
        
        # 创建简单的文字图像
        width, height = 1280, 720
        img = Image.new('RGB', (width, height), color=(73, 109, 137))
        d = ImageDraw.Draw(img)
        
        # 简化文本
        display_text = text[:50] + '...' if len(text) > 50 else text
        
        try:
            font_path = os.path.join(_root_dir, 'static/fonts/msyh.ttc')
            if os.path.exists(font_path):
                font = ImageFont.truetype(font_path, 32)
            else:
                font = ImageFont.load_default()
        except:
            font = ImageFont.load_default()
        
        # 居中绘制文本
        bbox = d.textbbox((0, 0), display_text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        x = (width - text_w) // 2
        y = (height - text_h) // 2
        d.text((x, y), display_text, font=font, fill=(255, 255, 255))
        
        if save_path is None:
            import tempfile
            save_path = tempfile.NamedTemporaryFile(prefix='placeholder-', suffix='.png', delete=False).name
        
        img.save(save_path)
        logger.info(f"[FlowAPIImage] 创建占位图像: {save_path}")
        return save_path
    
    @classmethod
    def get_models(cls) -> List[str]:
        """获取可用模型列表"""
        return cls.IMAGE_MODELS


# ============================================================
# 便捷函数
# ============================================================

def get_llm() -> NvidiaLLM:
    """获取 LLM 实例"""
    return NvidiaLLM()


def get_tts() -> CosyVoiceTTS:
    """获取 TTS 实例"""
    return CosyVoiceTTS()


def get_image_generator() -> FlowAPIImage:
    """获取图像生成器实例"""
    return FlowAPIImage()


# ============================================================
# 测试
# ============================================================

if __name__ == '__main__':
    print("=" * 50)
    print("  多 API 模块测试")
    print("=" * 50)
    
    # 测试 LLM
    print("\n[1] 测试 NVIDIA LLM...")
    llm = NvidiaLLM()
    print(f"    Base URL: {llm.base_url}")
    print(f"    Model: {llm.model}")
    
    # 测试 TTS
    print("\n[2] 测试 CosyVoice TTS...")
    tts = CosyVoiceTTS()
    print(f"    Base URL: {tts.base_url}")
    print(f"    Model: {tts.model}")
    print(f"    Voices: {tts.get_voices()}")
    
    # 测试图像生成
    print("\n[3] 测试 FlowAPI Image...")
    img = FlowAPIImage()
    print(f"    Base URL: {img.base_url}")
    print(f"    Model: {img.model}")
    print(f"    Models: {img.get_models()}")
    
    print("\n" + "=" * 50)
    print("  配置加载完成")
    print("=" * 50)