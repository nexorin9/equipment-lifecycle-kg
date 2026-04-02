"""维保管理页面

展示维保记录和维保到期预警面板。
"""

from typing import Any, List
import streamlit as st

from src.loaders import LoaderFactory
from src.alerts import MaintenanceAlert, AlertPriority
from src.web.components import data_table, metrics_row


def load_maintenance_data(data_dir: str) -> List[Any]:
    """加载维保记录数据

    Args:
        data_dir: 数据目录路径

    Returns:
        List[Any]: 维保记录列表
    """
    try:
        loader = LoaderFactory.create_maintenance_loader(data_dir)
        return loader.load()
    except Exception as e:
        st.error(f"加载维保记录失败: {str(e)}")
        return []


def load_alerts(data_dir: str, days: int = 90) -> List[Any]:
    """加载维保告警数据

    Args:
        data_dir: 数据目录路径
        days: 查询天数阈值

    Returns:
        List[Any]: 告警列表
    """
    try:
        alert_manager = MaintenanceAlert(use_neo4j=False, data_dir=data_dir)
        return alert_manager.get_due_alerts(days_threshold=days)
    except Exception as e:
        st.error(f"加载告警数据失败: {str(e)}")
        return []


def render_page():
    """渲染维保管理页面"""
    st.header("🔧 维保管理")

    data_dir = st.session_state.get("data_dir", "data")

    # 切换子页面
    subpage = st.radio(
        "功能",
        options=["维保预警", "维保记录"],
        horizontal=True,
        key="maintenance_subpage",
    )

    if subpage == "维保预警":
        render_alert_panel(data_dir)
    else:
        render_maintenance_records(data_dir)


def render_alert_panel(data_dir: str) -> None:
    """渲染维保预警面板

    Args:
        data_dir: 数据目录路径
    """
    st.subheader("⚠️ 维保到期预警")

    # 筛选器
    col1, col2 = st.columns([1, 1])
    with col1:
        days_threshold = st.slider(
            "查询天数",
            min_value=7,
            max_value=365,
            value=90,
            step=7,
            key="alert_days_threshold",
        )
    with col2:
        priority_filter = st.selectbox(
            "优先级筛选",
            options=["全部", "高", "中", "低"],
            index=0,
            key="alert_priority_filter",
        )

    # 加载告警数据
    alerts = load_alerts(data_dir, days_threshold)

    if not alerts:
        st.success("✅ 在设定的时间范围内没有维保预警，设备状态良好。")
        return

    # 应用优先级筛选
    if priority_filter != "全部":
        priority_map = {"高": AlertPriority.CRITICAL, "中": AlertPriority.WARNING, "低": AlertPriority.NOTICE}
        filtered_alerts = [a for a in alerts if a.priority == priority_map.get(priority_filter)]
    else:
        filtered_alerts = alerts

    # 统计指标
    critical_count = sum(1 for a in filtered_alerts if a.priority == AlertPriority.CRITICAL)
    warning_count = sum(1 for a in filtered_alerts if a.priority == AlertPriority.WARNING)
    notice_count = sum(1 for a in filtered_alerts if a.priority == AlertPriority.NOTICE)

    metrics_row([
        ("预警总数", f"{len(filtered_alerts)} 条", None),
        ("🔴 高优先级", f"{critical_count} 条", "🔴" if critical_count > 0 else "✅"),
        ("🟡 中优先级", f"{warning_count} 条", "🟡" if warning_count > 0 else "✅"),
        ("🟢 低优先级", f"{notice_count} 条", "🟢" if notice_count > 0 else "✅"),
    ])

    st.markdown("---")

    # 按优先级分组显示
    if critical_count > 0:
        st.error(f"🔴 **高优先级** - 需要立即处理（{critical_count} 条）")
        critical_alerts = [a for a in filtered_alerts if a.priority == AlertPriority.CRITICAL]
        _render_alert_table(critical_alerts)
        st.markdown("---")

    if warning_count > 0:
        st.warning(f"🟡 **中优先级** - 需要关注（{warning_count} 条）")
        warning_alerts = [a for a in filtered_alerts if a.priority == AlertPriority.WARNING]
        _render_alert_table(warning_alerts)
        st.markdown("---")

    if notice_count > 0:
        st.info(f"🟢 **低优先级** - 常规提醒（{notice_count} 条）")
        notice_alerts = [a for a in filtered_alerts if a.priority == AlertPriority.NOTICE]
        _render_alert_table(notice_alerts)

    # 导出功能
    st.markdown("---")
    if st.button("📥 导出告警报告"):
        from src.alerts.report import generate_markdown_report
        report = generate_markdown_report(filtered_alerts)
        st.download_button(
            label="下载 Markdown 报告",
            data=report,
            file_name="维保告警报告.md",
            mime="text/markdown",
        )


def _render_alert_table(alerts: List[Any]) -> None:
    """渲染告警表格

    Args:
        alerts: 告警列表
    """
    table_data = []
    for alert in alerts:
        table_data.append({
            "设备编号": alert.equipment_id,
            "设备名称": alert.equipment_name,
            "型号": alert.model,
            "科室": alert.department,
            "责任人": alert.responsible_person,
            "维保到期": alert.warranty_expiry,
            "剩余天数": f"{alert.days_remaining} 天" if not alert.is_overdue else f"已过期 {abs(alert.days_remaining)} 天",
            "最近维保": alert.last_maintenance_date or "无",
            "最近维保类型": alert.last_maintenance_type or "无",
        })
    data_table(table_data, key=f"alert_table_{id(alerts)}")


def render_maintenance_records(data_dir: str) -> None:
    """渲染维保记录列表

    Args:
        data_dir: 数据目录路径
    """
    st.subheader("📋 维保记录")

    # 加载数据
    maintenance_records = load_maintenance_data(data_dir)
    equipment_list = []

    try:
        eq_loader = LoaderFactory.create_equipment_loader(data_dir)
        equipment_list = eq_loader.load()
    except Exception:
        pass

    if not maintenance_records:
        st.info("暂无维保记录数据。")
        return

    # 统计
    total_records = len(maintenance_records)
    total_cost = sum(float(m.cost or 0) for m in maintenance_records)
    preventive_count = sum(1 for m in maintenance_records if m.maintenance_type == "预防性维护")
    breakdown_count = sum(1 for m in maintenance_records if m.maintenance_type == "故障维修")

    metrics_row([
        ("维保记录总数", f"{total_records} 条", None),
        ("维保总费用", f"¥{total_cost:,.2f}", None),
        ("预防性维护", f"{preventive_count} 条", "✅" if preventive_count > 0 else None),
        ("故障维修", f"{breakdown_count} 条", "⚠️" if breakdown_count > 0 else "✅"),
    ])

    st.markdown("---")

    # 筛选器
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        equipment_ids = ["全部"] + list(set(m.equipment_id for m in maintenance_records))
        selected_eq_id = st.selectbox(
            "设备编号",
            options=equipment_ids,
            key="maintenance_eq_filter",
        )
    with col2:
        maintenance_types = ["全部"] + list(set(m.maintenance_type for m in maintenance_records))
        selected_type = st.selectbox(
            "维保类型",
            options=maintenance_types,
            key="maintenance_type_filter",
        )
    with col3:
        date_sort = st.selectbox(
            "排序",
            options=["最新优先", "最旧优先"],
            key="maintenance_sort",
        )

    # 应用筛选
    filtered_records = maintenance_records
    if selected_eq_id != "全部":
        filtered_records = [r for r in filtered_records if r.equipment_id == selected_eq_id]
    if selected_type != "全部":
        filtered_records = [r for r in filtered_records if r.maintenance_type == selected_type]
    if date_sort == "最新优先":
        filtered_records = sorted(filtered_records, key=lambda r: r.maintenance_date, reverse=True)
    else:
        filtered_records = sorted(filtered_records, key=lambda r: r.maintenance_date)

    st.markdown(f"**共 {len(filtered_records)} 条维保记录**")

    # 转换为表格数据
    table_data = []
    for record in filtered_records:
        # 查找关联设备名称
        eq_name = ""
        for eq in equipment_list:
            if eq.equipment_id == record.equipment_id:
                eq_name = eq.name
                break

        table_data.append({
            "记录编号": record.record_id,
            "设备编号": record.equipment_id,
            "设备名称": eq_name,
            "维保类型": record.maintenance_type,
            "维保日期": record.maintenance_date,
            "维修商": record.vendor,
            "费用": f"¥{float(record.cost or 0):,.2f}",
            "备注": record.notes or "",
        })

    data_table(table_data, key="maintenance_table")

    # 维保记录详情
    st.markdown("---")
    with st.expander("查看维保记录详情"):
        if filtered_records:
            selected_record_id = st.selectbox(
                "选择记录编号",
                options=[r.record_id for r in filtered_records],
                key="maintenance_detail_select",
            )
            selected_record = next((r for r in filtered_records if r.record_id == selected_record_id), None)
            if selected_record:
                st.json({
                    "record_id": selected_record.record_id,
                    "equipment_id": selected_record.equipment_id,
                    "maintenance_type": selected_record.maintenance_type,
                    "maintenance_date": selected_record.maintenance_date,
                    "vendor": selected_record.vendor,
                    "cost": float(selected_record.cost) if selected_record.cost else 0.0,
                    "notes": selected_record.notes,
                })