"""可复用 UI 组件

提供设备卡片、告警横幅、表格组件等可复用界面元素。
"""

from typing import Any, Dict, List, Optional, Tuple
import streamlit as st
from datetime import datetime


def equipment_card(eq: Any) -> None:
    """渲染设备信息卡片

    Args:
        eq: 设备对象（Equipment 或字典）
    """
    equipment_id = getattr(eq, "equipment_id", "") or eq.get("equipment_id", "未知")
    name = getattr(eq, "name", "") or eq.get("name", "未知")
    model = getattr(eq, "model", "") or eq.get("model", "未知")
    department = getattr(eq, "department", "") or eq.get("department", "未知")
    responsible = getattr(eq, "responsible_person", "") or eq.get("responsible_person", "未知")
    warranty_expiry = getattr(eq, "warranty_expiry", "") or eq.get("warranty_expiry", "")
    purchase_amount = getattr(eq, "purchase_amount", 0) or eq.get("purchase_amount", 0)

    try:
        expiry_date = datetime.strptime(warranty_expiry, "%Y-%m-%d")
        days_remaining = (expiry_date - datetime.now()).days
        is_overdue = days_remaining < 0
    except Exception:
        days_remaining = None
        is_overdue = False

    # 卡片头部
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader(f"📟 {name}")
        st.caption(f"编号: {equipment_id}")
    with col2:
        if days_remaining is not None:
            if is_overdue:
                st.error("⚠️ 已过期")
            elif days_remaining <= 30:
                st.warning(f"⏰ {days_remaining} 天")
            else:
                st.success(f"✅ {days_remaining} 天")

    # 设备详情
    info_col1, info_col2, info_col3 = st.columns(3)
    with info_col1:
        st.markdown(f"**型号:** {model}")
        st.markdown(f"**科室:** {department}")
    with info_col2:
        st.markdown(f"**责任人:** {responsible}")
        st.markdown(f"**购置金额:** ¥{purchase_amount:,.2f}")
    with info_col3:
        st.markdown(f"**维保到期:** {warranty_expiry}")
        if days_remaining is not None and days_remaining <= 90:
            st.markdown(f"**剩余:** {days_remaining} 天")

    st.markdown("---")


def alert_banner(alerts: List[Any], title: str = "⚠️ 维保预警") -> None:
    """渲染告警横幅

    Args:
        alerts: 告警记录列表
        title: 横幅标题
    """
    if not alerts:
        st.success("✅ 目前没有维保预警，设备状态良好。")
        return

    critical = [a for a in alerts if getattr(a, "priority", None) and getattr(a.priority, "value", "") == "高"]
    warning = [a for a in alerts if getattr(a, "priority", None) and getattr(a.priority, "value", "") == "中"]
    notice = [a for a in alerts if getattr(a, "priority", None) and getattr(a.priority, "value", "") == "低"]

    if critical:
        st.error(f"{title} - {len(critical)} 台设备需要立即处理！")
        for alert in critical[:3]:
            _render_single_alert(alert)
        if len(critical) > 3:
            st.info(f"... 还有 {len(critical) - 3} 台高优先级设备")
    elif warning:
        st.warning(f"{title} - {len(warning)} 台设备需要注意")
    elif notice:
        st.info(f"{title} - {len(notice)} 台设备维保即将到期")


def _render_single_alert(alert: Any) -> None:
    """渲染单条告警信息"""
    equipment_name = getattr(alert, "equipment_name", "") or "未知"
    equipment_id = getattr(alert, "equipment_id", "") or ""
    model = getattr(alert, "model", "") or ""
    department = getattr(alert, "department", "") or ""
    responsible = getattr(alert, "responsible_person", "") or ""
    warranty_expiry = getattr(alert, "warranty_expiry", "") or ""
    days_remaining = getattr(alert, "days_remaining", 0) or 0
    is_overdue = getattr(alert, "is_overdue", False) or False

    status = f"已过期 {abs(days_remaining)} 天" if is_overdue else f"剩余 {days_remaining} 天"
    st.markdown(
        f"- **{equipment_name}**（{equipment_id}）| {model} | {department} | {status}"
    )


def data_table(
    data: List[Dict],
    columns: Optional[List[str]] = None,
    key: Optional[str] = None,
) -> None:
    """渲染数据表格

    Args:
        data: 数据列表
        columns: 要显示的列名列表
        key: 表格的唯一键
    """
    if not data:
        st.info("暂无数据")
        return

    # 如果没有指定列，使用第一条数据的键
    if columns is None:
        columns = list(data[0].keys()) if data else []

    # 构建表格数据
    table_data = []
    for row in data:
        table_row = {col: row.get(col, "") for col in columns}
        table_data.append(table_row)

    st.dataframe(
        table_data,
        use_container_width=True,
        hide_index=True,
        key=key,
    )


def metrics_row(metrics: List[Tuple[str, str, str]]) -> None:
    """渲染指标卡片行

    Args:
        metrics: [(标题, 数值, 图标), ...] 格式的列表
    """
    cols = st.columns(len(metrics))
    for i, (title, value, icon) in enumerate(metrics):
        with cols[i]:
            st.metric(label=title, value=value, delta=icon)


def priority_tag(priority: Any) -> str:
    """生成优先级标签

    Args:
        priority: 优先级枚举或字符串

    Returns:
        str: HTML 格式的优先级标签
    """
    if priority is None:
        return "⚪ 未知"

    priority_value = getattr(priority, "value", str(priority))

    if priority_value in ("高", "CRITICAL"):
        return "🔴 高"
    elif priority_value in ("中", "WARNING"):
        return "🟡 中"
    elif priority_value in ("低", "NOTICE"):
        return "🟢 低"
    else:
        return "⚪ 未知"


def warranty_status(warranty_expiry: str) -> Tuple[str, str]:
    """获取维保状态

    Args:
        warranty_expiry: 维保到期日期 (YYYY-MM-DD)

    Returns:
        Tuple[str, str]: (状态文本, 颜色)
    """
    try:
        expiry_date = datetime.strptime(warranty_expiry, "%Y-%m-%d")
        days_remaining = (expiry_date - datetime.now()).days

        if days_remaining < 0:
            return f"已过期 {abs(days_remaining)} 天", "red"
        elif days_remaining <= 7:
            return f"即将过期 {days_remaining} 天", "red"
        elif days_remaining <= 30:
            return f"30 天内到期 {days_remaining} 天", "orange"
        elif days_remaining <= 90:
            return f"90 天内到期 {days_remaining} 天", "yellow"
        else:
            return f"状态正常 {days_remaining} 天", "green"
    except Exception:
        return "日期异常", "gray"


def format_currency(amount: float) -> str:
    """格式化货币金额

    Args:
        amount: 金额

    Returns:
        str: 格式化后的金额字符串
    """
    return f"¥{amount:,.2f}"


def format_maintenance_record(record: Any) -> Dict[str, Any]:
    """格式化维保记录

    Args:
        record: 维保记录对象

    Returns:
        Dict[str, Any]: 格式化后的字典
    """
    record_id = getattr(record, "record_id", "") or record.get("record_id", "")
    equipment_id = getattr(record, "equipment_id", "") or record.get("equipment_id", "")
    maintenance_type = getattr(record, "maintenance_type", "") or record.get("maintenance_type", "")
    maintenance_date = getattr(record, "maintenance_date", "") or record.get("maintenance_date", "")
    vendor = getattr(record, "vendor", "") or record.get("vendor", "")
    cost = getattr(record, "cost", 0) or record.get("cost", 0)
    notes = getattr(record, "notes", "") or record.get("notes", "")

    return {
        "记录编号": record_id,
        "设备编号": equipment_id,
        "维保类型": maintenance_type,
        "维保日期": maintenance_date,
        "维修商": vendor,
        "费用": format_currency(float(cost)) if cost else "¥0.00",
        "备注": notes,
    }


def filter_dataframe(
    df_data: List[Dict],
    filters: Dict[str, Any],
) -> List[Dict]:
    """根据过滤器筛选数据

    Args:
        df_data: 原始数据列表
        filters: 过滤器字典 {列名: 过滤值}

    Returns:
        List[Dict]: 筛选后的数据
    """
    result = df_data
    for col, value in filters.items():
        if value and value != "全部":
            result = [row for row in result if str(row.get(col, "")) == str(value) or str(value).lower() in str(row.get(col, "")).lower()]
    return result