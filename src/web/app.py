"""Streamlit Web 应用主入口

提供医疗设备生命周期知识图谱的 Web 可视化仪表盘。
支持多页面导航：设备列表、维保记录、耗材追溯、知识图谱可视化和统计概览。
"""

import streamlit as st
import os
from pathlib import Path

# 页面配置
st.set_page_config(
    page_title="医疗设备生命周期知识图谱",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 数据目录配置
DATA_DIR = os.environ.get("DATA_DIR", "data")
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")


def get_data_dir() -> str:
    """获取数据目录路径

    优先使用环境变量 DATA_DIR，否则使用相对于项目根目录的 data 目录。
    """
    if os.path.isabs(DATA_DIR):
        return DATA_DIR
    # 相对于项目根目录
    project_root = Path(__file__).parent.parent.parent
    return str(project_root / DATA_DIR)


def init_session_state():
    """初始化会话状态

    用于在多次页面交互间保持状态。
    """
    if "data_dir" not in st.session_state:
        st.session_state.data_dir = get_data_dir()
    if "neo4j_available" not in st.session_state:
        st.session_state.neo4j_available = False
    if "current_page" not in st.session_state:
        st.session_state.current_page = "设备概览"


def render_sidebar():
    """渲染侧边栏导航"""
    with st.sidebar:
        st.title("🏥 设备生命周期管理")
        st.markdown("---")

        # 状态指示器
        if st.session_state.get("neo4j_available", False):
            st.success("✅ Neo4j 已连接")
        else:
            st.warning("⚠️ Neo4j 未连接（CSV 模式）")

        st.markdown("---")

        # 导航菜单
        pages = {
            "📊 设备概览": "equipment",
            "🔧 维保管理": "maintenance",
            "📦 耗材追溯": "consumables",
            "🕸️ 知识图谱": "graph_viz",
            "💬 自然语言查询": "nl_query",
            "📈 统计概览": "stats",
        }

        st.markdown("### 导航菜单")
        for label, key in pages.items():
            if st.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state.current_page = key
                st.rerun()

        st.markdown("---")

        # 数据源信息
        st.caption(f"数据目录: `{st.session_state.data_dir}`")


def render_header():
    """渲染页面头部"""
    st.title("🏥 医疗设备生命周期知识图谱")
    st.markdown(
        "基于 Neo4j 知识图谱的医疗设备全生命周期管理，支持设备台账、维保预警、耗材追溯和自然语言查询。"
    )
    st.markdown("---")


def main():
    """主应用入口"""
    init_session_state()
    render_sidebar()
    render_header()

    # 动态导入并渲染页面
    current_page = st.session_state.get("current_page", "equipment")

    # 动态页面路由
    page_modules = {
        "equipment": "src.web.pages.equipment_page",
        "maintenance": "src.web.pages.maintenance_page",
        "consumables": "src.web.pages.consumables_page",
        "graph_viz": "src.web.pages.graph_viz_page",
        "nl_query": "src.web.pages.nl_query_page",
        "stats": "src.web.pages.stats_page",
    }

    page_names = {
        "equipment": "设备列表",
        "maintenance": "维保管理",
        "consumables": "耗材追溯",
        "graph_viz": "知识图谱",
        "nl_query": "自然语言查询",
        "stats": "统计概览",
    }

    if current_page in page_modules:
        try:
            module = __import__(page_modules[current_page], fromlist=["render_page"])
            module.render_page()
        except Exception as e:
            st.error(f"页面加载失败: {str(e)}")
            st.info("请确保已构建知识图谱（运行 `kgctl build`）后再访问各功能页面。")


if __name__ == "__main__":
    main()