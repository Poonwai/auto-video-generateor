# 📁 项目文件夹规范文档

本文档定义了 `auto-video-generateor` 项目的文件夹组织规范，所有新增文件和目录应遵循此规范。

---

## 一、项目整体结构

```
f:/github/                          # 项目根目录
│
├── 📄 配置文件
│   ├── config.env                  # 环境变量配置（API密钥等敏感信息）
│   ├── .env                        # 本地环境变量（可选，不提交到仓库）
│   ├── .gitignore                  # Git 忽略规则
│   ├── .dockerignore               # Docker 忽略规则
│   ├── requirements.txt            # Python 依赖声明
│   ├── requirements-pin.txt        # Python 依赖锁定版本
│   ├── docker-compose.yml          # Docker Compose 配置
│   └── Dockerfile                  # Docker 构建配置
│
├── 📄 文档文件
│   ├── README.md                   # 项目主文档
│   ├── LICENSE                     # 开源许可证
│   └── FOLDER_STRUCTURE.md         # 本文档：文件夹规范
│
├── 📄 入口文件
│   └── main.py                     # 主程序入口
│
├── 📂 auto_video_generateor/       # 核心业务代码模块
│   ├── __init__.py
│   ├── common_utils.py             # 通用工具函数
│   ├── video_generateor.py         # 视频生成核心逻辑
│   ├── ppt_utils.py                # PPT 处理工具
│   ├── resource_checking.py        # 资源校验
│   ├── checking_webui.py           # 校验界面
│   └── v*_webui.py                 # 各版本 Web UI 界面
│
├── 📂 api_test/                    # API 测试模块
│   ├── __init__.py
│   ├── config.py                   # API 配置管理
│   ├── list_models.py              # 模型列表获取
│   ├── test_chat.py                # 对话测试
│   ├── test_all_models.py          # 批量测试
│   ├── results/                    # 测试结果输出
│   └── README.md                   # 模块说明
│
├── 📂 static/                      # 静态资源目录
│   ├── fonts/                      # 字体文件
│   │   └── *.ttc, *.ttf
│   └── *.png, *.jpg                # 图片资源
│
└── 📂 mnt/                         # 运行时生成的材料（不提交到仓库）
    └── materials/                  # 生成的视频素材
        └── {username}/{code_name}/ # 按用户和项目组织
```

---

## 二、目录职责说明

### 2.1 根目录配置文件

| 文件名 | 用途 | 是否提交到仓库 |
|--------|------|---------------|
| `config.env` | 环境变量模板（包含占位符） | ✅ 是 |
| `.env` | 本地实际环境变量 | ❌ 否 |
| `requirements.txt` | Python 依赖声明 | ✅ 是 |
| `requirements-pin.txt` | 依赖锁定版本 | ✅ 是 |
| `.gitignore` | Git 忽略规则 | ✅ 是 |
| `.dockerignore` | Docker 忽略规则 | ✅ 是 |
| `docker-compose.yml` | Docker Compose 配置 | ✅ 是 |
| `Dockerfile` | Docker 构建配置 | ✅ 是 |

### 2.2 核心业务代码 (`auto_video_generateor/`)

存放项目的核心业务逻辑代码。

**命名规范：**
- 模块文件：小写字母 + 下划线，如 `common_utils.py`
- Web UI 版本：`v{版本号}_{描述}_webui.py`，如 `v4_free_checking_webui.py`
- 工具类：`{功能}_utils.py`，如 `ppt_utils.py`

### 2.3 API 测试模块 (`api_test/`)

存放 API 测试相关的脚本和配置。

**目录结构：**
```
api_test/
├── __init__.py          # 包初始化
├── config.py            # 配置管理（从环境变量读取）
├── list_models.py       # 模型列表获取脚本
├── test_*.py            # 测试脚本（以 test_ 开头）
├── results/             # 测试结果输出目录
│   └── *.json           # JSON 格式的测试结果
└── README.md            # 模块说明文档
```

**命名规范：**
- 测试脚本：`test_{功能}.py`
- 工具脚本：`{功能}.py`
- 结果文件：`{类型}_{时间戳}.json` 或 `{类型}_latest.json`

### 2.4 静态资源 (`static/`)

存放项目使用的静态资源文件。

**子目录规范：**
| 子目录 | 用途 | 文件类型 |
|--------|------|----------|
| `fonts/` | 字体文件 | `.ttc`, `.ttf`, `.otf` |
| `images/` | 图片资源（可选） | `.png`, `.jpg`, `.svg` |
| 根目录 | 常用图片 | `.png`, `.jpg` |

### 2.5 运行时材料 (`mnt/`)

存放程序运行时生成的文件，不提交到代码仓库。

**目录结构：**
```
mnt/
└── materials/
    └── {username}/           # 用户目录
        └── {code_name}/      # 项目目录
            ├── metadata.json # 元数据
            ├── story.txt     # 故事文本
            ├── video.mp4     # 生成的视频
            ├── audio/        # 音频文件
            │   └── audio_*.mp3
            ├── image/        # 图片文件
            │   └── image_*.png
            ├── text/         # 文本文件
            │   └── text_*.txt
            └── resource/     # 资源配置
                └── resource_*.json
```

---

## 三、新增目录/文件规范

### 3.1 新增功能模块

如果需要新增功能模块，请按以下规范创建：

```
{module_name}/                # 模块目录（小写+下划线）
├── __init__.py               # 必须：包初始化
├── config.py                 # 可选：配置管理
├── {功能}.py                 # 功能实现文件
├── tests/                    # 可选：单元测试
│   └── test_*.py
└── README.md                 # 推荐：模块说明
```

### 3.2 新增测试模块

测试相关的代码统一放在对应模块的 `tests/` 子目录或独立的测试模块中：

```
# 方式一：模块内测试
{module_name}/
└── tests/
    ├── __init__.py
    └── test_*.py

# 方式二：独立测试模块
{module_name}_test/
├── __init__.py
├── config.py
├── test_*.py
└── results/
```

### 3.3 新增文档

文档文件放置规范：

| 文档类型 | 位置 | 命名规范 |
|----------|------|----------|
| 项目级文档 | 根目录 | 大写，如 `README.md`, `CHANGELOG.md` |
| 模块说明 | 模块目录 | `README.md` |
| API 文档 | `docs/` 或 `api/` | 小写，如 `api_reference.md` |

---

## 四、命名规范汇总

### 4.1 文件命名

| 类型 | 规范 | 示例 |
|------|------|------|
| Python 模块 | 小写 + 下划线 | `common_utils.py` |
| Python 包 | 小写 + 下划线 | `auto_video_generateor/` |
| 测试文件 | `test_` 前缀 | `test_chat.py` |
| 配置文件 | 小写 | `config.py`, `config.env` |
| Markdown | 项目级大写，其他小写 | `README.md`, `usage.md` |

### 4.2 目录命名

| 类型 | 规范 | 示例 |
|------|------|------|
| 功能模块 | 小写 + 下划线 | `auto_video_generateor/` |
| 静态资源 | 小写 | `static/`, `fonts/` |
| 输出目录 | 小写 | `results/`, `output/` |
| 临时目录 | 小写 | `tmp/`, `cache/` |

### 4.3 变量/函数命名（Python）

| 类型 | 规范 | 示例 |
|------|------|------|
| 变量 | 小写 + 下划线 | `api_key`, `base_url` |
| 函数 | 小写 + 下划线 | `get_api_config()` |
| 类 | 大驼峰 | `VideoGenerator` |
| 常量 | 大写 + 下划线 | `DEFAULT_TIMEOUT` |

---

## 五、.gitignore 规范

以下内容应添加到 `.gitignore`：

```gitignore
# 运行时生成文件
mnt/
*.mp4
*.mp3
*.wav

# 环境变量（实际配置）
.env

# Python
__pycache__/
*.py[cod]
*.egg-info/
dist/
build/

# 测试结果（可选择性忽略）
api_test/results/*.json
!api_test/results/.gitkeep

# IDE
.idea/
.vscode/
*.swp
```

---

## 六、扩展建议

### 6.1 建议新增的目录

根据项目发展，可考虑新增以下目录：

| 目录 | 用途 |
|------|------|
| `docs/` | 详细文档，如 API 文档、架构设计 |
| `scripts/` | 部署脚本、自动化脚本 |
| `tests/` | 项目级单元测试和集成测试 |
| `examples/` | 使用示例代码 |
| `configs/` | 多环境配置文件 |

### 6.2 目录权限建议

| 目录 | Git 提交 | Docker 挂载 | 说明 |
|------|----------|-------------|------|
| `auto_video_generateor/` | ✅ | ✅ | 核心代码 |
| `api_test/` | ✅ | ✅ | 测试模块 |
| `static/` | ✅ | ✅ | 静态资源 |
| `mnt/` | ❌ | ✅ | 运行时数据 |
| `api_test/results/` | ❌ (仅 .gitkeep) | ✅ | 测试输出 |

---

## 七、变更历史

| 日期 | 版本 | 变更内容 |
|------|------|----------|
| 2024-02-04 | v1.0 | 初始版本，定义项目文件夹规范 |

---

> 📌 **提示**：本规范文档应随项目发展持续更新。如有疑问或建议，请提出 Issue 或 PR。