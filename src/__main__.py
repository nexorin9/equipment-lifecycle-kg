"""支持 python -m equipment_lifecycle_kg 的入口"""

import sys
import os

# 将 src 目录添加到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.cli.main import cli

if __name__ == "__main__":
    cli()
