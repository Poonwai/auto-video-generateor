"""
获取可用模型列表

调用 OpenAI 兼容的 /v1/models 端点获取 API 支持的所有模型。

使用方法:
    python -m api_test.list_models
    
    或直接运行:
    python api_test/list_models.py
"""

import os
import sys
import json
import requests
from datetime import datetime

# 解决 Windows 命令行编码问题
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 确保可以导入同级模块
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from api_test.config import get_api_config, get_headers


def list_models(save_to_file=True):
    """
    获取 API 支持的所有模型列表
    
    Args:
        save_to_file: 是否保存结果到文件
        
    Returns:
        list: 模型列表，每个元素包含模型信息
    """
    config = get_api_config()
    headers = get_headers()
    
    url = f"{config['base_url']}/v1/models"
    
    print(f"正在请求: {url}")
    print("-" * 50)
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        models = data.get('data', [])
        
        print(f"[OK] 成功获取模型列表，共 {len(models)} 个模型:\n")
        
        # 打印模型列表
        for i, model in enumerate(models, 1):
            model_id = model.get('id', 'unknown')
            owned_by = model.get('owned_by', 'unknown')
            print(f"  {i:3}. {model_id}")
            if owned_by != 'unknown':
                print(f"       +-- owned_by: {owned_by}")
        
        # 保存到文件
        if save_to_file:
            results_dir = os.path.join(os.path.dirname(__file__), 'results')
            os.makedirs(results_dir, exist_ok=True)
            
            result_file = os.path.join(results_dir, 'models.json')
            result_data = {
                'timestamp': datetime.now().isoformat(),
                'base_url': config['base_url'],
                'total_models': len(models),
                'models': models
            }
            
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result_data, f, ensure_ascii=False, indent=2)
            
            print(f"\n[FILE] 结果已保存到: {result_file}")
        
        return models
        
    except requests.exceptions.ConnectionError:
        print(f"[ERROR] 连接失败: 无法连接到 {config['base_url']}")
        print("   请检查 API 地址是否正确，以及网络是否通畅。")
        return []
        
    except requests.exceptions.Timeout:
        print(f"[ERROR] 请求超时: 连接 {config['base_url']} 超时")
        return []
        
    except requests.exceptions.HTTPError as e:
        print(f"[ERROR] HTTP 错误: {e}")
        try:
            error_detail = response.json()
            print(f"   详细信息: {json.dumps(error_detail, ensure_ascii=False)}")
        except:
            print(f"   响应内容: {response.text[:500]}")
        return []
        
    except Exception as e:
        print(f"[ERROR] 未知错误: {e}")
        return []


def get_model_ids():
    """
    获取所有模型的 ID 列表
    
    Returns:
        list: 模型 ID 字符串列表
    """
    models = list_models(save_to_file=False)
    return [model.get('id', '') for model in models if model.get('id')]


if __name__ == '__main__':
    print("=" * 50)
    print("  FlowAPI 模型列表查询工具")
    print("=" * 50)
    print()
    
    models = list_models()
    
    print()
    print("=" * 50)
    if models:
        print(f"  查询完成，共发现 {len(models)} 个可用模型")
    else:
        print("  查询失败，请检查配置和网络连接")
    print("=" * 50)