# API 测试模块

用于测试 OpenAI 兼容的 API 端点，获取可用模型列表并进行对话测试。

## 目录结构

```
api_test/
├── __init__.py          # 包初始化
├── config.py            # API 配置管理
├── list_models.py       # 获取模型列表
├── test_chat.py         # 测试单个模型对话
├── test_all_models.py   # 批量测试所有模型
├── results/             # 测试结果存放目录
│   └── .gitkeep
└── README.md            # 本文档
```

## 配置说明

API 配置存储在项目根目录的 `config.env` 文件中：

```env
# FlowAPI 配置
FLOWAPI_BASE_URL=http://38.165.40.233:38000
FLOWAPI_API_KEY=sk-flowapi-xiaobin
```

## 使用方法

### 1. 获取模型列表

```bash
# 方式一：作为模块运行
python -m api_test.list_models

# 方式二：直接运行脚本
python api_test/list_models.py
```

输出示例：
```
正在请求: http://38.165.40.233:38000/v1/models
--------------------------------------------------
✅ 成功获取模型列表，共 5 个模型:

    1. gpt-3.5-turbo
    2. gpt-4
    3. claude-3-opus
    ...

📁 结果已保存到: api_test/results/models.json
```

### 2. 测试单个模型

```bash
# 使用默认模型（第一个可用模型）
python -m api_test.test_chat

# 指定模型名称
python -m api_test.test_chat gpt-3.5-turbo

# 指定模型和自定义问题
python -m api_test.test_chat gpt-3.5-turbo "请写一首关于春天的诗"
```

### 3. 批量测试所有模型

```bash
python -m api_test.test_all_models
```

该命令会：
1. 获取所有可用模型列表
2. 逐个测试每个模型的对话能力
3. 生成测试报告并保存到 `results/` 目录

## 测试结果

测试结果保存在 `results/` 目录下：

| 文件名 | 说明 |
|--------|------|
| `models.json` | 模型列表 |
| `test_results_YYYYMMDD_HHMMSS.json` | 带时间戳的测试结果 |
| `test_results_latest.json` | 最新测试结果副本 |

### 结果格式示例

```json
{
  "timestamp": "2024-02-04T14:30:00",
  "base_url": "http://38.165.40.233:38000",
  "total_models": 5,
  "tested_models": 5,
  "successful": 4,
  "failed": 1,
  "details": [
    {
      "model": "gpt-3.5-turbo",
      "tests": [
        {
          "success": true,
          "prompt": "你好，请用一句话介绍一下你自己。",
          "response": "你好！我是一个AI助手...",
          "elapsed_time": 2.35,
          "usage": {
            "prompt_tokens": 15,
            "completion_tokens": 28,
            "total_tokens": 43
          }
        }
      ]
    }
  ]
}
```

## 代码调用

也可以在 Python 代码中调用这些功能：

```python
from api_test.config import get_api_config
from api_test.list_models import list_models, get_model_ids
from api_test.test_chat import test_chat
from api_test.test_all_models import test_all_models

# 获取配置
config = get_api_config()
print(f"API 地址: {config['base_url']}")

# 获取模型列表
models = list_models()

# 获取模型 ID 列表
model_ids = get_model_ids()

# 测试单个模型
result = test_chat(model_name="gpt-3.5-turbo", prompt="你好")

# 批量测试
results = test_all_models()
```

## 注意事项

1. **网络要求**：确保能够访问配置的 API 地址
2. **超时设置**：默认请求超时为 30 秒（模型列表）和 120 秒（对话）
3. **请求间隔**：批量测试时，每个模型之间间隔 1 秒，避免请求过快
4. **结果保存**：测试结果自动保存到 `results/` 目录，无需手动创建