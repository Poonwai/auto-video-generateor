import hashlib
import base64
import sys
import os

# ============================================================
# 代理配置 - 让 localhost 绕过代理
# ============================================================
os.environ.setdefault('NO_PROXY', 'localhost,127.0.0.1,0.0.0.0')
os.environ.setdefault('no_proxy', 'localhost,127.0.0.1,0.0.0.0')

# ============================================================
# 版本选择配置
# ============================================================
# 可以在代码中直接设置版本，无需命令行参数
# 可选值: "1", "2", "3", "4", "5" 或 "simple", "qianfan", "free", "checking", "multi"
# 设置为 None 则使用命令行参数或默认版本
VERSION = "5"  # 默认使用 v5 多API版本
# ============================================================

# 自行在环境变量设置参数
from dotenv import load_dotenv

try:
    if os.path.exists('.env'):
        load_dotenv('.env')
    else:
        load_dotenv('config.env')
except:
    print('load env file failed!')

# 版本选择逻辑：命令行参数优先，其次使用 VERSION 变量
if len(sys.argv) >= 2:
    version = sys.argv[1]
elif VERSION:
    version = VERSION
else:
    version = "4"  # 默认使用 v4

# 根据版本导入对应的 demo
if version in ["1", "simple"]:
    from auto_video_generateor.v1_simple_webui import demo
elif version in ["2", "qianfan"]:
    from auto_video_generateor.v2_qianfan_based_webui import demo
elif version in ["3", "free"]:
    from auto_video_generateor.v3_free_webui import demo
elif version in ["4", "checking"]:
    from auto_video_generateor.v4_free_checking_webui import demo
elif version in ["5", "multi"]:
    from auto_video_generateor.v5_multi_api_webui import demo
else:
    print(f"未知版本: {version}")
    print("可用版本: 1(simple), 2(qianfan), 3(free), 4(checking), 5(multi)")
    sys.exit(1)


def auth_checking(username, password):
    password_true = username
    return password in [password_true, password_true.lower(), password_true.upper()]


if __name__ == "__main__":
    print(f"启动版本: {version}")
    demo.queue(max_size=1022).launch(
        server_name="0.0.0.0",
        # inbrowser=True,
        share=True,
        server_port=9020,
        quiet=True,
        auth=auth_checking,
        auth_message='欢迎来到自动视频生成的世界！'
    )
