#!/usr/bin/env python3
"""kgctl - 医疗设备生命周期知识图谱 CLI 工具

独立入口脚本，支持直接运行：
    python kgctl.py --help
    ./kgctl.py --help
"""

import sys
import os

# 将当前目录添加到 Python 路径，以便导入 src 模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.cli.main import cli

if __name__ == "__main__":
    cli()
