"""设备列表页面

展示设备台账，支持按科室筛选和搜索。
"""

from typing import Any, List
import streamlit as st
from datetime import datetime

from src.loaders import LoaderFactory
from src.web.components import equipment_card, data_table, metrics_row


def load_equipment_data(data_dir: str) -> List[Any]:
    """加载设备数据

    Args:
        data_dir: 数据目录路径

    Returns:
        List[Any]: 设备列表
    """
    try:
        loader = LoaderFactory.create_equipment_loader(data_dir)
        return loader.load()
    except Exception as e:
        st.error(f"加载设备数据失败: {str(e)}")
        return []


def load_departments(data_dir: str) -> List[str]:
    """加载科室列表

    Args:
        data_dir: 数据目录路径

    Returns:
        List[str]: 科室名称列表
    """
    try:
        loader = LoaderFactory.create_department_loader(data_dir)
        departments = loader.load()
        return [d.name for d in departments]
    except Exception:
        # 降级：从设备数据中提取科室
        equipment_list = load_equipment_data(data_dir)
        departments = set(eq.department for eq in equipment_list)
        return sorted(list(departments))


def render_equipment_list(equipment_list: List[Any], title: str = "设备列表") -> None:
    """渲染设备列表

    Args:
        equipment_list: 设备列表
        title: 列表标题
    """
    if not equipment_list:
        st.info("暂无设备数据")
        return

    st.subheader(f"{title} ({len(equipment_list)} 台)")

    # 转换为字典列表用于表格显示
    table_data = []
    for eq in equipment_list:
        try:
            expiry_date = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
            days_remaining = (expiry_date - datetime.now()).days
            is_overdue = days_remaining < 0
        except Exception:
            days_remaining = None
            is_overdue = False

        table_data.append({
            "设备编号": eq.equipment_id,
            "设备名称": eq.name,
            "型号": eq.model,
            "科室": eq.department,
            "责任人": eq.responsible_person,
            "维保到期": eq.warranty_expiry,
            "剩余天数": f"{days_remaining} 天" if days_remaining is not None else "未知",
            "状态": "⚠️ 已过期" if is_overdue else ("⏰ 即将到期" if days_remaining and days_remaining <= 30 else "✅ 正常"),
            "购置金额": f"¥{eq.purchase_amount:,.2f}",
        })

    data_table(table_data, key="equipment_table")


def render_page():
    """渲染设备列表页面"""
    st.header("📊 设备台账")

    data_dir = st.session_state.get("data_dir", "data")

    # 加载数据
    equipment_list = load_equipment_data(data_dir)
    departments = load_departments(data_dir)

    if not equipment_list:
        st.warning("暂无设备数据，请先运行 `kgctl build` 构建知识图谱。")
        return

    # 统计指标
    total_count = len(equipment_list)
    total_value = sum(eq.purchase_amount for eq in equipment_list)

    # 计算维保状态
    today = datetime.now()
    overdue_count = 0
    due_30_count = 0
    due_90_count = 0

    for eq in equipment_list:
        try:
            expiry_date = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
            days_remaining = (expiry_date - today).days
            if days_remaining < 0:
                overdue_count += 1
            elif days_remaining <= 30:
                due_30_count += 1
            elif days_remaining <= 90:
                due_90_count += 1
        except Exception:
            continue

    metrics_row([
        ("设备总数", f"{total_count} 台", None),
        ("设备总值", f"¥{total_value:,.2f}", None),
        ("已过期", f"{overdue_count} 台", "🔴" if overdue_count > 0 else "✅"),
        ("30天内到期", f"{due_30_count} 台", "⚠️" if due_30_count > 0 else "✅"),
    ])

    st.markdown("---")

    # 筛选器
    col1, col2 = st.columns([1, 3])
    with col1:
        selected_dept = st.selectbox(
            "筛选科室",
            options=["全部"] + departments,
            index=0,
            key="equipment_dept_filter",
        )
    with col2:
        search_term = st.text_input(
            "搜索设备",
            placeholder="输入设备名称或编号",
            key="equipment_search",
        )

    # 应用筛选
    filtered_equipment = equipment_list
    if selected_dept != "全部":
        filtered_equipment = [
            eq for eq in filtered_equipment
            if selected_dept.lower() in eq.department.lower()
        ]
    if search_term:
        filtered_equipment = [
            eq for eq in filtered_equipment
            if search_term.lower() in eq.name.lower()
            or search_term.lower() in eq.equipment_id.lower()
            or search_term.lower() in eq.model.lower()
        ]

    st.markdown(f"**共 {len(filtered_equipment)} 台设备**")

    # 切换视图
    view_mode = st.radio(
        "视图模式",
        options=["表格视图", "卡片视图"],
        horizontal=True,
        key="equipment_view_mode",
    )

    if view_mode == "表格视图":
        render_equipment_list(filtered_equipment)
    else:
        # 卡片视图
        for eq in filtered_equipment:
            equipment_card(eq)

    # 设备详情弹窗
    st.markdown("---")
    with st.expander("查看设备详情"):
        selected_id = st.selectbox(
            "选择设备编号",
            options=[eq.equipment_id for eq in filtered_equipment],
            key="equipment_detail_select",
        )
        if selected_id:
            selected_eq = next((eq for eq in filtered_equipment if eq.equipment_id == selected_id), None)
            if selected_eq:
                st.json({
                    "equipment_id": selected_eq.equipment_id,
                    "name": selected_eq.name,
                    "model": selected_eq.model,
                    "department": selected_eq.department,
                    "responsible_person": selected_eq.responsible_person,
                    "purchase_date": selected_eq.purchase_date,
                    "warranty_expiry": selected_eq.warranty_expiry,
                    "purchase_amount": selected_eq.purchase_amount,
                    "is_under_warranty": selected_eq.is_under_warranty,
                    "days_until_warranty_expiry": selected_eq.days_until_warranty_expiry,
                })