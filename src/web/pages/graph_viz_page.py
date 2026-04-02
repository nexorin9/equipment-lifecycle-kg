"""知识图谱可视化页面

使用 pyvis 渲染知识图谱的交互式可视化。
"""

from typing import Any, Dict, List
import streamlit as st
import streamlit.components.v1 as components

from src.loaders import LoaderFactory


def load_all_data(data_dir: str) -> Dict[str, List[Any]]:
    """加载所有数据

    Args:
        data_dir: 数据目录路径

    Returns:
        Dict[str, List[Any]]: 包含所有数据的字典
    """
    try:
        return LoaderFactory.load_all(data_dir)
    except Exception as e:
        st.error(f"加载数据失败: {str(e)}")
        return {}


def build_pyvis_network(
    data: Dict[str, List[Any]],
    max_nodes: int = 100,
) -> "pyvis.network.Network":
    """构建 pyvis 网络图

    Args:
        data: 包含所有数据的字典
        max_nodes: 最大节点数

    Returns:
        pyvis.network.Network: 网络图对象
    """
    try:
        from pyvis.network import Network
    except ImportError:
        st.error("pyvis 未安装，请运行 `pip install pyvis`")
        return None

    net = Network(
        height="600px",
        width="100%",
        bgcolor="#ffffff",
        font_color="#333333",
        directed=True,
        notebook=True,
        cdn_resources="remote",
    )

    # 节点颜色配置
    node_colors = {
        "Equipment": "#4CAF50",  # 绿色
        "Department": "#2196F3",  # 蓝色
        "Supplier": "#FF9800",  # 橙色
        "Consumable": "#9C27B0",  # 紫色
        "Maintenance": "#F44336",  # 红色
        "Contract": "#607D8B",  # 灰蓝色
    }

    node_count = 0

    # 添加设备节点
    equipment_list = data.get("equipment", [])
    for eq in equipment_list[:max_nodes]:
        if node_count >= max_nodes:
            break
        net.add_node(
            f"EQ:{eq.equipment_id}",
            label=eq.name,
            title=f"设备: {eq.name}\n型号: {eq.model}\n科室: {eq.department}",
            color=node_colors.get("Equipment", "#4CAF50"),
            size=20,
        )
        node_count += 1

    # 添加科室节点
    departments = data.get("departments", [])
    for dept in departments:
        if node_count >= max_nodes:
            break
        net.add_node(
            f"DEPT:{dept.department_id}",
            label=dept.name,
            title=f"科室: {dept.name}\n人数: {dept.staff_count}\n床位数: {dept.bed_count}",
            color=node_colors.get("Department", "#2196F3"),
            size=25,
        )
        node_count += 1

    # 添加供应商节点
    suppliers = data.get("suppliers", [])
    for supp in suppliers:
        if node_count >= max_nodes:
            break
        net.add_node(
            f"SUP:{supp.supplier_id}",
            label=supp.name,
            title=f"供应商: {supp.name}",
            color=node_colors.get("Supplier", "#FF9800"),
            size=15,
        )
        node_count += 1

    # 添加耗材节点
    consumables = data.get("consumables", [])
    for cons in consumables:
        if node_count >= max_nodes:
            break
        net.add_node(
            f"CON:{cons.consumable_id}",
            label=cons.name,
            title=f"耗材: {cons.name}\n型号: {cons.equipment_model}",
            color=node_colors.get("Consumable", "#9C27B0"),
            size=12,
        )
        node_count += 1

    # 添加关系
    equipment_map = {eq.equipment_id: eq for eq in equipment_list}

    # 设备-科室关系
    for eq in equipment_list:
        if hasattr(eq, "department"):
            for dept in departments:
                if dept.name == eq.department:
                    net.add_edge(
                        f"EQ:{eq.equipment_id}",
                        f"DEPT:{dept.department_id}",
                        title="所属",
                        color="#2196F3",
                    )
                    break

    # 设备-耗材关系
    for cons in consumables:
        for eq in equipment_list:
            if eq.model == cons.equipment_model:
                net.add_edge(
                    f"EQ:{eq.equipment_id}",
                    f"CON:{cons.consumable_id}",
                    title="使用",
                    color="#9C27B0",
                )
                break

    # 供应商-耗材关系
    for cons in consumables:
        net.add_edge(
            f"SUP:{cons.supplier_id}",
            f"CON:{cons.consumable_id}",
            title="供应",
            color="#FF9800",
        )

    # 配置物理引擎
    net.set_options("""
    var options = {
        "physics": {
            "forceAtlas2Based": {
                "gravitationalConstant": -50,
                "centralGravity": 0.01,
                "springLength": 100,
                "springConstant": 0.08,
                "damping": 0.4
            },
            "maxVelocity": 50,
            "solver": "forceAtlas2Based",
            "timestep": 0.35,
            "stabilization": {
                "iterations": 150,
                "updateInterval": 25
            }
        },
        "edges": {
            "color": {
                "inherit": true
            },
            "smooth": {
                "enabled": true,
                "type": "continuous"
            }
        },
        "nodes": {
            "borderWidth": 2,
            "borderWidthSelected": 4,
            "shadow": {
                "enabled": true,
                "color": "rgba(0,0,0,0.2)",
                "size": 5,
                "x": 2,
                "y": 2
            }
        },
        "interaction": {
            "hover": true,
            "tooltipDelay": 100,
            "hideEdgesOnDrag": true,
            "navigationButtons": true
        }
    }
    """)

    return net


def render_page():
    """渲染知识图谱可视化页面"""
    st.header("🕸️ 知识图谱可视化")

    data_dir = st.session_state.get("data_dir", "data")

    # 加载数据
    data = load_all_data(data_dir)

    if not data:
        st.warning("暂无数据可视图谱，请先运行 `kgctl build` 构建知识图谱。")
        return

    # 统计信息
    equipment_count = len(data.get("equipment", []))
    department_count = len(data.get("departments", []))
    supplier_count = len(data.get("suppliers", []))
    consumable_count = len(data.get("consumables", []))
    maintenance_count = len(data.get("maintenance", []))

    st.success(f"""
    **图谱统计**
    - 设备节点: {equipment_count}
    - 科室节点: {department_count}
    - 供应商节点: {supplier_count}
    - 耗材节点: {consumable_count}
    - 维保记录: {maintenance_count}
    """)

    st.markdown("---")

    # 可视化选项
    st.subheader("可视化选项")

    col1, col2 = st.columns([1, 1])
    with col1:
        max_nodes = st.slider(
            "最大节点数",
            min_value=10,
            max_value=500,
            value=100,
            step=10,
            key="graph_max_nodes",
        )
    with col2:
        physics_enabled = st.checkbox(
            "启用物理引擎",
            value=True,
            key="graph_physics",
        )

    # 渲染图谱
    st.subheader("图谱可视化")

    with st.spinner("正在构建图谱..."):
        try:
            net = build_pyvis_network(data, max_nodes=max_nodes)

            if net:
                # 生成 HTML
                html_content = net.generate_html()

                # 使用 streamlit components 嵌入
                components.html(
                    html_content,
                    height=700,
                    scrolling=True,
                )

                # 下载选项
                st.markdown("---")
                st.download_button(
                    label="📥 下载图谱 HTML",
                    data=html_content,
                    file_name="knowledge_graph.html",
                    mime="text/html",
                )

        except Exception as e:
            st.error(f"图谱渲染失败: {str(e)}")
            st.info("请确保 pyvis 已正确安装。如问题持续，可能是浏览器兼容性导致。")

    # 图例
    st.markdown("---")
    st.subheader("图例")

    legend_col1, legend_col2, legend_col3 = st.columns(3)
    with legend_col1:
        st.markdown("🟢 **设备节点** - 绿色，代表医疗设备")
        st.markdown("🔵 **科室节点** - 蓝色，代表医院科室")
    with legend_col2:
        st.markdown("🟠 **供应商节点** - 橙色，代表耗材供应商")
        st.markdown("🟣 **耗材节点** - 紫色，代表设备耗材")
    with legend_col3:
        st.markdown("🔴 **维保记录** - 红色，代表设备维保历史")

    # 交互说明
    st.markdown("---")
    with st.expander("📖 交互说明"):
        st.markdown("""
        **图谱交互操作：**

        1. **缩放**：使用鼠标滚轮或触摸板缩放
        2. **平移**：点击并拖拽空白区域移动视图
        3. **选中节点**：点击节点查看详情
        4. **拖拽节点**：可以拖动节点调整布局
        5. **右键菜单**：右键点击节点可查看更多选项
        6. **物理引擎**：节点会自动排列，可通过物理模拟调整位置

        **节点说明：**
        - 节点大小可能表示重要性（度数）
        - 边的粗细可能表示关系强度
        - 不同颜色代表不同类型的实体
        """)