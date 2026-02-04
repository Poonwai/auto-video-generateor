# -*- coding: utf-8 -*-
"""
DeepSeek 和图片生成 API 测试

测试内容：
1. DeepSeek LLM (通过 NVIDIA API) - 文本生成
2. FlowAPI - 图片生成

使用方法：
    python api_test/test_deepseek_image.py
"""

import os
import sys
import json
import time
import base64
import requests
from pathlib import Path

# 添加项目根目录到路径
_root_dir = Path(__file__).parent.parent
sys.path.insert(0, str(_root_dir))

# 加载环境变量
from dotenv import load_dotenv
_env_file = _root_dir / 'config.env'
if _env_file.exists():
    load_dotenv(_env_file)
elif Path('.env').exists():
    load_dotenv('.env')


# ==================== DeepSeek LLM 配置 ====================
LLM_CONFIG = {
    'base_url': os.getenv('NVIDIA_BASE_URL', 'https://integrate.api.nvidia.com/v1'),
    'api_key': os.getenv('NVIDIA_API_KEY', ''),
    'model': os.getenv('LLM_MODEL', 'deepseek-ai/deepseek-v3.2'),
    'temperature': 0.7,
    'max_tokens': 2000,
    'timeout': 120
}

# ==================== FlowAPI 图片配置 ====================
IMAGE_CONFIG = {
    'base_url': os.getenv('FLOWAPI_BASE_URL', 'http://38.165.40.233:38000'),
    'api_key': os.getenv('FLOWAPI_API_KEY', ''),
    'model': 'gemini-3.0-pro-image-landscape',
    'timeout': 120
}


# ==================== DeepSeek LLM 测试 ====================
def test_deepseek_chat(prompt: str = "你好，请简单介绍一下你自己。", max_retries: int = 3) -> str:
    """
    测试 DeepSeek LLM 对话能力
    
    Args:
        prompt: 测试提示词
        max_retries: 最大重试次数
        
    Returns:
        模型回复内容
    """
    url = f"{LLM_CONFIG['base_url']}/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {LLM_CONFIG['api_key']}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": LLM_CONFIG['model'],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": LLM_CONFIG['temperature'],
        "max_tokens": LLM_CONFIG['max_tokens']
    }
    
    print(f"\n{'='*60}")
    print("📝 DeepSeek LLM 测试")
    print(f"{'='*60}")
    print(f"🔗 URL: {url}")
    print(f"🤖 模型: {LLM_CONFIG['model']}")
    print(f"📤 输入: {prompt}")
    print("-" * 60)
    
    for attempt in range(max_retries):
        try:
            print(f"⏳ 正在请求... (尝试 {attempt + 1}/{max_retries})")
            start_time = time.time()
            
            response = requests.post(
                url, 
                json=payload, 
                headers=headers, 
                timeout=LLM_CONFIG['timeout']
            )
            response.raise_for_status()
            
            elapsed = time.time() - start_time
            result = response.json()
            content = result['choices'][0]['message']['content'].strip()
            
            # 移除 think 标签（如果存在）
            import re
            content = re.sub(r'<think>.*?</think>\s*', '', content, flags=re.DOTALL)
            
            print(f"✅ 请求成功！耗时: {elapsed:.2f}s")
            print(f"📥 输出:\n{content}")
            print(f"{'='*60}\n")
            
            return content
            
        except requests.exceptions.Timeout:
            print(f"⚠️  请求超时 (尝试 {attempt + 1}/{max_retries})")
            if attempt < max_retries - 1:
                print("   等待 2 秒后重试...")
                time.sleep(2)
        except requests.exceptions.RequestException as e:
            print(f"❌ 请求失败: {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
        except (KeyError, IndexError, json.JSONDecodeError) as e:
            print(f"❌ 解析失败: {e}")
            return ""
    
    print(f"❌ 已达最大重试次数 ({max_retries})")
    return ""


# ==================== FlowAPI 图片生成测试 ====================
def test_image_generation(prompt: str = "一只可爱的熊猫在竹林中吃竹子", save_dir: str = None) -> str:
    """
    测试 FlowAPI 图片生成
    
    Args:
        prompt: 图片描述提示词
        save_dir: 保存目录，默认为 api_test/results
        
    Returns:
        生成的图片路径
    """
    url = f"{IMAGE_CONFIG['base_url']}/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {IMAGE_CONFIG['api_key']}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": IMAGE_CONFIG['model'],
        "messages": [{"role": "user", "content": prompt}],
        "stream": True  # 必须开启流式模式
    }
    
    print(f"\n{'='*60}")
    print("🖼️  FlowAPI 图片生成测试")
    print(f"{'='*60}")
    print(f"🔗 URL: {url}")
    print(f"🎨 模型: {IMAGE_CONFIG['model']}")
    print(f"📤 输入: {prompt}")
    print("-" * 60)
    
    try:
        print("⏳ 正在生成图片...")
        start_time = time.time()
        
        response = requests.post(
            url, 
            json=payload, 
            headers=headers, 
            stream=True,
            timeout=IMAGE_CONFIG['timeout']
        )
        response.raise_for_status()
        
        # 解析流式响应
        full_content = ""
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    json_str = line_str[6:]
                    if json_str.strip() == '[DONE]':
                        break
                    try:
                        chunk = json.loads(json_str)
                        delta = chunk.get('choices', [{}])[0].get('delta', {})
                        content = delta.get('content', '')
                        full_content += content
                    except json.JSONDecodeError:
                        continue
        
        elapsed = time.time() - start_time
        print(f"✅ 响应接收完成！耗时: {elapsed:.2f}s")
        
        # 提取图像数据
        import re
        image_data = None
        
        # 检查 base64 图像
        base64_match = re.search(r'data:image/\w+;base64,([A-Za-z0-9+/=]+)', full_content)
        if base64_match:
            image_data = base64.b64decode(base64_match.group(1))
            print("📦 提取到 base64 图像数据")
        else:
            # 检查是否包含图像 URL（按优先级尝试多种模式）
            img_url = None
            
            # 模式1: Markdown 图片语法 ![...](url)
            md_match = re.search(r'!\[.*?\]\((https?://[^\s\)]+)\)', full_content)
            if md_match:
                img_url = md_match.group(1)
                print("📝 匹配到 Markdown 图片语法")
            
            # 模式2: Google Cloud Storage URL（不带扩展名）
            if not img_url:
                gcs_match = re.search(r'(https://storage\.googleapis\.com/[^\s<>"\']+)', full_content)
                if gcs_match:
                    img_url = gcs_match.group(1)
                    print("☁️  匹配到 Google Cloud Storage URL")
            
            # 模式3: 普通图像 URL（带扩展名）
            if not img_url:
                url_match = re.search(r'(https?://[^\s<>"\']+\.(?:png|jpg|jpeg|gif|webp))', full_content)
                if url_match:
                    img_url = url_match.group(1)
                    print("🔗 匹配到普通图像 URL")
            
            # 模式4: 任意图像路径 URL（最后尝试）
            if not img_url:
                any_url_match = re.search(r'(https://[^\s<>"\']+/image/[^\s<>"\']+)', full_content)
                if any_url_match:
                    img_url = any_url_match.group(1)
                    print("🌐 匹配到通用图像 URL")
            
            if img_url:
                print(f"🔗 提取到图像 URL: {img_url[:80]}...")
                
                try:
                    img_response = requests.get(img_url, timeout=30)
                    if img_response.status_code == 200:
                        image_data = img_response.content
                        print("📦 成功下载图像")
                    else:
                        print(f"⚠️  图像下载失败: HTTP {img_response.status_code}")
                except Exception as e:
                    print(f"⚠️  图像下载错误: {e}")
        
        if image_data:
            # 保存图像
            if save_dir is None:
                save_dir = _root_dir / 'api_test' / 'results'
            else:
                save_dir = Path(save_dir)
            
            save_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = time.strftime('%Y%m%d_%H%M%S')
            save_path = save_dir / f'test_image_{timestamp}.png'
            
            with open(save_path, 'wb') as f:
                f.write(image_data)
            
            print(f"💾 图片已保存: {save_path}")
            print(f"{'='*60}\n")
            
            return str(save_path)
        else:
            print(f"⚠️  无法提取图像数据")
            print(f"📄 响应内容预览: {full_content[:500]}...")
            print(f"{'='*60}\n")
            return ""
            
    except requests.exceptions.Timeout:
        print("❌ 请求超时")
        return ""
    except requests.exceptions.RequestException as e:
        print(f"❌ 请求失败: {e}")
        return ""
    except Exception as e:
        print(f"❌ 处理失败: {e}")
        import traceback
        traceback.print_exc()
        return ""


# ==================== 主函数 ====================
def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("  API 测试工具 - DeepSeek & 图片生成")
    print("=" * 60)
    
    # 显示配置信息
    print("\n📋 配置信息:")
    print(f"   LLM Base URL: {LLM_CONFIG['base_url']}")
    print(f"   LLM Model: {LLM_CONFIG['model']}")
    print(f"   LLM API Key: {LLM_CONFIG['api_key'][:20]}..." if len(LLM_CONFIG['api_key']) > 20 else f"   LLM API Key: {LLM_CONFIG['api_key']}")
    print(f"   Image Base URL: {IMAGE_CONFIG['base_url']}")
    print(f"   Image Model: {IMAGE_CONFIG['model']}")
    print(f"   Image API Key: {IMAGE_CONFIG['api_key'][:20]}..." if len(IMAGE_CONFIG['api_key']) > 20 else f"   Image API Key: {IMAGE_CONFIG['api_key']}")
    
    # 测试 DeepSeek LLM
    print("\n" + "-" * 60)
    print("▶ 开始测试 DeepSeek LLM...")
    print("-" * 60)
    
    llm_result = test_deepseek_chat("你好，请用一句话介绍一下深度学习。")
    
    if llm_result:
        print("✅ DeepSeek LLM 测试通过！")
    else:
        print("❌ DeepSeek LLM 测试失败！")
    
    # 测试图片生成
    print("\n" + "-" * 60)
    print("▶ 开始测试 FlowAPI 图片生成...")
    print("-" * 60)
    
    image_path = test_image_generation("一只可爱的熊猫在竹林中吃竹子，卡通风格")
    
    if image_path:
        print("✅ 图片生成测试通过！")
    else:
        print("❌ 图片生成测试失败！")
    
    # 总结
    print("\n" + "=" * 60)
    print("  测试完成")
    print("=" * 60)
    print(f"   DeepSeek LLM: {'✅ 通过' if llm_result else '❌ 失败'}")
    print(f"   图片生成: {'✅ 通过' if image_path else '❌ 失败'}")
    print("=" * 60 + "\n")


if __name__ == '__main__':
    main()