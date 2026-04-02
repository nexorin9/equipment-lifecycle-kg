"""耗材追溯页面

支持按设备型号查询耗材及其供应商信息。
"""

from typing import Any, List, Optional
import streamlit as st

from src.loaders import LoaderFactory
from src.web.components import data_table, metrics_row


def load_consumables_data(data_dir: str) -> List[Any]:
    """加载耗材数据

    Args:
        data_dir: 数据目录路径

    Returns:
        List[Any]: 耗材列表
    """
    try:
        loader = LoaderFactory.create_consumable_loader(data_dir)
        return loader.load()
    except Exception as e:
        st.error(f"加载耗材数据失败: {str(e)}")
        return []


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
    except Exception:
        return []


def load_suppliers(data_dir: str) -> List[Any]:
    """加载供应商数据

    Args:
        data_dir: 数据目录路径

    Returns:
        List[Any]: 供应商列表
    """
    try:
        loader = LoaderFactory.create_supplier_loader(data_dir)
        return loader.load()
    except Exception:
        return []


def get_unique_models(consumables: List[Any]) -> List[str]:
    """获取所有唯一的设备型号

    Args:
        consumables: 耗材列表

    Returns:
        List[str]: 型号列表
    """
    models = set()
    for c in consumables:
        if hasattr(c, "equipment_model") and c.equipment_model:
            models.add(c.equipment_model)
    return sorted(list(models))


def get_supplier_by_id(suppliers: List[Any], supplier_id: str) -> Optional[Any]:
    """根据供应商ID查找供应商

    Args:
        suppliers: 供应商列表
        supplier_id: 供应商ID

    Returns:
        Optional[Any]: 供应商对象
    """
    for s in suppliers:
        if hasattr(s, "supplier_id") and s.supplier_id == supplier_id:
            return s
        if hasattr(s, "name") and s.name == supplier_id:
            return s
    return None


def render_page():
    """渲染耗材追溯页面"""
    st.header("📦 耗材追溯")

    data_dir = st.session_state.get("data_dir", "data")

    # 加载数据
    consumables = load_consumables_data(data_dir)
    equipment_list = load_equipment_data(data_dir)
    suppliers = load_suppliers(data_dir)

    if not consumables:
        st.warning("暂无耗材数据。")
        return

    # 获取设备型号列表
    models = get_unique_models(consumables)

    # 统计
    total_consumables = len(consumables)
    total_suppliers = len(suppliers)

    # 计算总库存价值（估算）
    total_value = sum(float(c.unit_price or 0) * int(c.safety_stock or 0) for c in consumables)

    # 获取使用耗材的设备数
    equipment_models = set(eq.model for eq in equipment_list)
    covered_models = set(m for m in models if m in equipment_models)

    metrics_row([
        ("耗材种类", f"{total_consumables} 种", None),
        ("供应商数", f"{total_suppliers} 家", None),
        ("设备型号", f"{len(covered_models)} 个", None),
        ("估算库存价值", f"¥{total_value:,.2f}", None),
    ])

    st.markdown("---")

    # 切换视图模式
    view_mode = st.radio(
        "视图模式",
        options=["按型号浏览", "耗材列表", "供应商视图"],
        horizontal=True,
        key="consumables_view_mode",
    )

    if view_mode == "按型号浏览":
        render_browse_by_model(consumables, models, suppliers)
    elif view_mode == "耗材列表":
        render_consumables_list(consumables, suppliers)
    else:
        render_supplier_view(consumables, suppliers)


def render_browse_by_model(
    consumables: List[Any],
    models: List[str],
    suppliers: List[Any],
) -> None:
    """按设备型号浏览耗材

    Args:
        consumables: 耗材列表
        models: 设备型号列表
        suppliers: 供应商列表
    """
    st.subheader("按设备型号浏览")

    # 型号选择器
    selected_model = st.selectbox(
        "选择设备型号",
        options=["全部"] + models,
        key="consumables_model_select",
    )

    if selected_model == "全部":
        filtered_consumables = consumables
    else:
        filtered_consumables = [c for c in consumables if c.equipment_model == selected_model]

    st.markdown(f"**型号 {selected_model} 共有 {len(filtered_consumables)} 种耗材**")

    # 按型号分组显示
    grouped = {}
    for c in filtered_consumables:
        model = c.equipment_model or "未知"
        if model not in grouped:
            grouped[model] = []
        grouped[model].append(c)

    for model, model_consumables in grouped.items():
        with st.expander(f"📱 {model} ({len(model_consumables)} 种)"):
            table_data = []
            for c in model_consumables:
                supplier = get_supplier_by_id(suppliers, c.supplier_id)
                supplier_name = supplier.name if supplier else c.supplier_id

                table_data.append({
                    "耗材编号": c.consumable_id,
                    "耗材名称": c.name,
                    "单位": c.unit,
                    "单价": f"¥{float(c.unit_price or 0):,.2f}",
                    "安全库存": c.safety_stock,
                    "供应商": supplier_name,
                })
            data_table(table_data, key=f"consumable_model_{model}")


def render_consumables_list(
    consumables: List[Any],
    suppliers: List[Any],
) -> None:
    """渲染耗材列表

    Args:
        consumables: 耗材列表
        suppliers: 供应商列表
    """
    st.subheader("耗材列表")

    # 筛选器
    col1, col2 = st.columns([1, 1])
    with col1:
        search_term = st.text_input(
            "搜索耗材",
            placeholder="输入耗材名称或编号",
            key="consumables_search",
        )
    with col2:
        sort_by = st.selectbox(
            "排序",
            options=["名称", "单价", "安全库存"],
            key="consumables_sort",
        )

    # 应用筛选
    filtered = consumables
    if search_term:
        filtered = [
            c for c in filtered
            if search_term.lower() in c.name.lower()
            or search_term.lower() in c.consumable_id.lower()
        ]

    if sort_by == "名称":
        filtered = sorted(filtered, key=lambda c: c.name)
    elif sort_by == "单价":
        filtered = sorted(filtered, key=lambda c: float(c.unit_price or 0), reverse=True)
    else:
        filtered = sorted(filtered, key=lambda c: int(c.safety_stock or 0), reverse=True)

    st.markdown(f"**共 {len(filtered)} 种耗材**")

    # 表格数据
    table_data = []
    for c in filtered:
        supplier = get_supplier_by_id(suppliers, c.supplier_id)
        supplier_name = supplier.name if supplier else c.supplier_id

        table_data.append({
            "耗材编号": c.consumable_id,
            "耗材名称": c.name,
            "适用型号": c.equipment_model,
            "单位": c.unit,
            "单价": f"¥{float(c.unit_price or 0):,.2f}",
            "安全库存": c.safety_stock,
            "供应商": supplier_name,
        })

    data_table(table_data, key="consumables_list_table")

    # 耗材详情
    st.markdown("---")
    with st.expander("查看耗材详情"):
        if filtered:
            selected_id = st.selectbox(
                "选择耗材编号",
                options=[c.consumable_id for c in filtered],
                key="consumable_detail_select",
            )
            selected = next((c for c in filtered if c.consumable_id == selected_id), None)
            if selected:
                st.json({
                    "consumable_id": selected.consumable_id,
                    "name": selected.name,
                    "equipment_model": selected.equipment_model,
                    "unit": selected.unit,
                    "unit_price": float(selected.unit_price) if selected.unit_price else 0.0,
                    "supplier_id": selected.supplier_id,
                    "safety_stock": int(selected.safety_stock) if selected.safety_stock else 0,
                })


def render_supplier_view(
    consumables: List[Any],
    suppliers: List[Any],
) -> None:
    """渲染供应商视图

    Args:
        consumables: 耗材列表
        suppliers: 供应商列表
    """
    st.subheader("供应商视图")

    if not suppliers:
        st.info("暂无供应商数据。")
        return

    # 按供应商分组耗材
    supplier_consumables = {}
    for c in consumables:
        supplier_id = c.supplier_id
        if supplier_id not in supplier_consumables:
            supplier_consumables[supplier_id] = []
        supplier_consumables[supplier_id].append(c)

    # 供应商选择器
    supplier_options = ["全部"] + [s.name for s in suppliers]
    selected_supplier = st.selectbox(
        "选择供应商",
        options=supplier_options,
        key="supplier_select",
    )

    # 统计
    if selected_supplier == "全部":
        filtered_suppliers = suppliers
    else:
        filtered_suppliers = [s for s in suppliers if s.name == selected_supplier]

    total_consumable_count = sum(
        len(supplier_consumables.get(s.supplier_id, [])) for s in filtered_suppliers
    )

    st.markdown(f"**共 {len(filtered_suppliers)} 家供应商，供应 {total_consumable_count} 种耗材**")

    # 显示供应商及其耗材
    for supplier in filtered_suppliers:
        consumable_list = supplier_consumables.get(supplier.supplier_id, [])

        with st.expander(f"🏢 {supplier.name} ({len(consumable_list)} 种耗材)"):
            if not consumable_list:
                st.info("该供应商暂无耗材记录")
                continue

            table_data = []
            for c in consumable_list:
                table_data.append({
                    "耗材编号": c.consumable_id,
                    "耗材名称": c.name,
                    "适用型号": c.equipment_model,
                    "单位": c.unit,
                    "单价": f"¥{float(c.unit_price or 0):,.2f}",
                    "安全库存": c.safety_stock,
                })
            data_table(table_data, key=f"supplier_consumables_{supplier.supplier_id}")