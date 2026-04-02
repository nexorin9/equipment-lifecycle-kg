"""FastAPI REST API 模块

提供设备生命周期知识图谱的 HTTP API 接口。
"""

from src.api.main import app
from src.api.config import APIConfig

__all__ = ["app", "APIConfig"]
