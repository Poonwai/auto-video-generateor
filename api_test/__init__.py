"""
API 测试模块

用于测试 OpenAI 兼容的 API 端点，获取可用模型列表并进行对话测试。

使用方法:
    1. 获取模型列表: python -m api_test.list_models
    2. 测试单个模型: python -m api_test.test_chat [model_name]
    3. 测试所有模型: python -m api_test.test_all_models
"""

from .config import get_api_config

__all__ = ['get_api_config']