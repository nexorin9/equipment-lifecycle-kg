"""Web 可视化模块 - Streamlit 应用入口

提供医疗设备生命周期知识图谱的 Web 可视化界面。
包含设备管理、维保预警、耗材追溯、知识图谱可视化和自然语言查询等功能。
"""

from src.web.app import main

__all__ = ["main"]