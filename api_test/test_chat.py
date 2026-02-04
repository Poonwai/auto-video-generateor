"""
测试模型对话功能

调用 OpenAI 兼容的 /v1/chat/completions 端点测试模型对话能力。

使用方法:
    # 使用默认模型（第一个可用模型）
    python -m api_test.test_chat
    
    # 指定模型名称
    python -m api_test.test_chat gpt-3.5-turbo
    
    # 指定模型和自定义问题
    python -m api_test.test_chat gpt-3.5-turbo "请写一首关于春天的诗"
"""

import os
import sys
import json
import time
import requests
from datetime import datetime

# 解决 Windows 命令行编码问题
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 确保可以导入同级模块
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from api_test.config import get_api_config, get_headers
from api_test.list_models import get_model_ids


# 默认测试问题
DEFAULT_PROMPT = "你好，请用一句话介绍一下你自己。"


def test_chat(model_name=None, prompt=None, max_tokens=500, temperature=0.7):
    """
    测试模型对话功能
    
    Args:
        model_name: 模型名称，如果为 None 则使用第一个可用模型
        prompt: 测试问题，如果为 None 则使用默认问题
        max_tokens: 最大返回 token 数
        temperature: 温度参数
        
    Returns:
        dict: 包含测试结果的字典
    """
    config = get_api_config()
    headers = get_headers()
    
    # 如果没有指定模型，获取第一个可用模型
    if model_name is None:
        print("未指定模型，正在获取可用模型列表...")
        model_ids = get_model_ids()
        if not model_ids:
            print("[ERROR] 无法获取模型列表")
            return None
        model_name = model_ids[0]
        print(f"将使用第一个模型: {model_name}")
    
    if prompt is None:
        prompt = DEFAULT_PROMPT
    
    url = f"{config['base_url']}/v1/chat/completions"
    
    payload = {
        "model": model_name,
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": temperature
    }
    
    print()
    print(f"[MODEL] 模型: {model_name}")
    print(f"[QUERY] 问题: {prompt}")
    print("-" * 50)
    
    start_time = time.time()
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=120)
        response.raise_for_status()
        
        elapsed_time = time.time() - start_time
        data = response.json()
        
        # 提取回复内容
        choices = data.get('choices', [])
        if choices:
            content = choices[0].get('message', {}).get('content', '')
            finish_reason = choices[0].get('finish_reason', 'unknown')
        else:
            content = ''
            finish_reason = 'no_choices'
        
        # 提取 token 使用情况
        usage = data.get('usage', {})
        prompt_tokens = usage.get('prompt_tokens', 0)
        completion_tokens = usage.get('completion_tokens', 0)
        total_tokens = usage.get('total_tokens', 0)
        
        print(f"[OK] 回复:")
        print(f"   {content}")
        print()
        print(f"[STATS] 统计:")
        print(f"   - 耗时: {elapsed_time:.2f} 秒")
        print(f"   - Token 使用: {prompt_tokens} (输入) + {completion_tokens} (输出) = {total_tokens} (总计)")
        print(f"   - 结束原因: {finish_reason}")
        
        return {
            'success': True,
            'model': model_name,
            'prompt': prompt,
            'response': content,
            'elapsed_time': elapsed_time,
            'usage': usage,
            'finish_reason': finish_reason,
            'timestamp': datetime.now().isoformat()
        }
        
    except requests.exceptions.ConnectionError:
        print(f"[ERROR] 连接失败: 无法连接到 {config['base_url']}")
        return {
            'success': False,
            'model': model_name,
            'error': 'connection_error',
            'message': f"无法连接到 {config['base_url']}"
        }
        
    except requests.exceptions.Timeout:
        print(f"[ERROR] 请求超时")
        return {
            'success': False,
            'model': model_name,
            'error': 'timeout',
            'message': '请求超时'
        }
        
    except requests.exceptions.HTTPError as e:
        error_msg = str(e)
        try:
            error_detail = response.json()
            error_msg = json.dumps(error_detail, ensure_ascii=False)
        except:
            error_msg = response.text[:500]
        
        print(f"[ERROR] HTTP 错误: {e}")
        print(f"   详细信息: {error_msg}")
        
        return {
            'success': False,
            'model': model_name,
            'error': 'http_error',
            'message': error_msg
        }
        
    except Exception as e:
        print(f"[ERROR] 未知错误: {e}")
        return {
            'success': False,
            'model': model_name,
            'error': 'unknown',
            'message': str(e)
        }


if __name__ == '__main__':
    print("=" * 50)
    print("  FlowAPI 模型对话测试工具")
    print("=" * 50)
    
    # 解析命令行参数
    model_name = None
    prompt = None
    
    if len(sys.argv) >= 2:
        model_name = sys.argv[1]
    
    if len(sys.argv) >= 3:
        prompt = sys.argv[2]
    
    result = test_chat(model_name=model_name, prompt=prompt)
    
    print()
    print("=" * 50)
    if result and result.get('success'):
        print("  测试完成 [OK]")
    else:
        print("  测试失败 [FAILED]")
    print("=" * 50)