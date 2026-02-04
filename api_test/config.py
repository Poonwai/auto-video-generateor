"""
API 配置管理模块

从 config.env 环境变量文件读取 FlowAPI 配置。
"""

import os
from dotenv import load_dotenv

# 加载环境变量
_root_dir = os.path.dirname(os.path.dirname(__file__))
_env_file = os.path.join(_root_dir, 'config.env')

if os.path.exists(_env_file):
    load_dotenv(_env_file)
elif os.path.exists('.env'):
    load_dotenv('.env')


def get_api_config():
    """
    获取 API 配置信息
    
    Returns:
        dict: 包含 base_url 和 api_key 的配置字典
    """
    return {
        'base_url': os.getenv('FLOWAPI_BASE_URL', 'http://38.165.40.233:38000'),
        'api_key': os.getenv('FLOWAPI_API_KEY', ''),
    }


def get_headers():
    """
    获取 API 请求头
    
    Returns:
        dict: 包含 Authorization 和 Content-Type 的请求头
    """
    config = get_api_config()
    return {
        'Authorization': f"Bearer {config['api_key']}",
        'Content-Type': 'application/json'
    }


# 直接导出的常量（方便其他模块使用）
API_BASE_URL = os.getenv('FLOWAPI_BASE_URL', 'http://38.165.40.233:38000')
API_KEY = os.getenv('FLOWAPI_API_KEY', '')


if __name__ == '__main__':
    # 测试配置读取
    config = get_api_config()
    print("=== FlowAPI 配置信息 ===")
    print(f"Base URL: {config['base_url']}")
    print(f"API Key: {config['api_key'][:20]}..." if len(config['api_key']) > 20 else f"API Key: {config['api_key']}")