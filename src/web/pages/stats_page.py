"""统计概览页面

展示设备维保统计、科室分布等综合信息。
"""

from typing import Any, Dict, List
import streamlit as st
from datetime import datetime

from src.loaders import LoaderFactory
from src.web.components import data_table, metrics_row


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


def calculate_maintenance_stats(equipment_list: List[Any]) -> Dict[str, Any]:
    """计算维保统计

    Args:
        equipment_list: 设备列表

    Returns:
        Dict[str, Any]: 统计结果
    """
    today = datetime.now()
    total = len(equipment_list)
    overdue = 0
    due_30 = 0
    due_90 = 0
    active = 0

    for eq in equipment_list:
        try:
            expiry = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
            days_remaining = (expiry - today).days
            if days_remaining < 0:
                overdue += 1
            elif days_remaining <= 30:
                due_30 += 1
            elif days_remaining <= 90:
                due_90 += 1
            else:
                active += 1
        except Exception:
            continue

    return {
        "total": total,
        "overdue": overdue,
        "due_30": due_30,
        "due_90": due_90,
        "active": active,
    }


def calculate_department_stats(
    equipment_list: List[Any],
    departments: List[Any],
) -> List[Dict[str, Any]]:
    """计算科室统计

    Args:
        equipment_list: 设备列表
        departments: 科室列表

    Returns:
        List[Dict[str, Any]]: 科室统计列表
    """
    today = datetime.now()

    # 按科室分组设备
    dept_equipment: Dict[str, List[Any]] = {}
    for eq in equipment_list:
        dept = eq.department
        if dept not in dept_equipment:
            dept_equipment[dept] = []
        dept_equipment[dept].append(eq)

    # 计算每个科室的统计
    dept_stats = []
    for dept in departments:
        dept_eqs = dept_equipment.get(dept.name, [])

        total_value = sum(eq.purchase_amount for eq in dept_eqs)
        overdue_count = 0
        due_30_count = 0

        for eq in dept_eqs:
            try:
                expiry = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
                days_remaining = (expiry - today).days
                if days_remaining < 0:
                    overdue_count += 1
                elif days_remaining <= 30:
                    due_30_count += 1
            except Exception:
                continue

        dept_stats.append({
            "department_id": dept.department_id,
            "department_name": dept.name,
            "staff_count": dept.staff_count,
            "bed_count": dept.bed_count,
            "equipment_count": len(dept_eqs),
            "total_value": total_value,
            "overdue_count": overdue_count,
            "due_30_count": due_30_count,
        })

    # 按设备数量排序
    dept_stats.sort(key=lambda x: x["equipment_count"], reverse=True)
    return dept_stats


def calculate_supplier_stats(
    consumables: List[Any],
    suppliers: List[Any],
) -> Dict[str, Any]:
    """计算供应商统计

    Args:
        consumables: 耗材列表
        suppliers: 供应商列表

    Returns:
        Dict[str, Any]: 供应商统计
    """
    # 按供应商分组耗材
    supplier_consumables: Dict[str, List[Any]] = {}
    for c in consumables:
        sid = c.supplier_id
        if sid not in supplier_consumables:
            supplier_consumables[sid] = []
        supplier_consumables[sid].append(c)

    # 计算每个供应商的统计
    supplier_stats = []
    for supp in suppliers:
        cons_list = supplier_consumables.get(supp.supplier_id, [])
        total_value = sum(float(c.unit_price or 0) * int(c.safety_stock or 0) for c in cons_list)

        supplier_stats.append({
            "supplier_id": supp.supplier_id,
            "supplier_name": supp.name,
            "consumable_count": len(cons_list),
            "estimated_value": total_value,
        })

    supplier_stats.sort(key=lambda x: x["consumable_count"], reverse=True)
    return {
        "total_suppliers": len(suppliers),
        "total_consumables": len(consumables),
        "supplier_stats": supplier_stats,
    }


def render_page():
    """渲染统计概览页面"""
    st.header("📈 统计概览")

    data_dir = st.session_state.get("data_dir", "data")

    # 加载数据
    data = load_all_data(data_dir)

    if not data:
        st.warning("暂无统计数据可用。")
        return

    equipment_list = data.get("equipment", [])
    departments = data.get("departments", [])
    consumables = data.get("consumables", [])
    suppliers = data.get("suppliers", [])
    maintenance_records = data.get("maintenance", [])

    if not equipment_list:
        st.info("暂无设备数据。")
        return

    # ========== 总体统计 ==========
    st.subheader("📊 总体统计")

    maint_stats = calculate_maintenance_stats(equipment_list)
    total_value = sum(eq.purchase_amount for eq in equipment_list)

    # 计算维保费用
    total_maintenance_cost = sum(float(m.cost or 0) for m in maintenance_records)
    avg_maintenance_cost = (
        total_maintenance_cost / len(maintenance_records) if maintenance_records else 0
    )

    metrics_row([
        ("设备总数", f"{maint_stats['total']} 台", None),
        ("设备总值", f"¥{total_value:,.2f}", None),
        ("维保总费用", f"¥{total_maintenance_cost:,.2f}", None),
        ("平均维保费用", f"¥{avg_maintenance_cost:,.2f}", "📊"),
    ])

    st.markdown("---")

    # ========== 维保状态分布 ==========
    st.subheader("🔧 维保状态分布")

    maint_col1, maint_col2 = st.columns(2)
    with maint_col1:
        metrics_row([
            ("✅ 正常", f"{maint_stats['active']} 台", "✅" if maint_stats['active'] > 0 else None),
            ("⚠️ 30天内到期", f"{maint_stats['due_30']} 台", "⚠️" if maint_stats['due_30'] > 0 else "✅"),
        ])
    with maint_col2:
        metrics_row([
            ("🔴 已过期", f"{maint_stats['overdue']} 台", "🔴" if maint_stats['overdue'] > 0 else "✅"),
            ("🟡 90天内到期", f"{maint_stats['due_90']} 台", "🟡" if maint_stats['due_90'] > 0 else "✅"),
        ])

    # 维保状态图表
    if maint_stats["total"] > 0:
        chart_data = {
            "状态": ["正常", "30天内到期", "90天内到期", "已过期"],
            "设备数量": [
                maint_stats["active"],
                maint_stats["due_30"],
                maint_stats["due_90"] - maint_stats["due_30"],
                maint_stats["overdue"],
            ],
        }
        st.bar_chart(chart_data, x="状态", y="设备数量", horizontal=False)

    st.markdown("---")

    # ========== 科室分布 ==========
    st.subheader("🏥 科室分布")

    if departments:
        dept_stats = calculate_department_stats(equipment_list, departments)

        # 科室统计表
        table_data = []
        for ds in dept_stats:
            status = "⚠️ 有问题" if ds["overdue_count"] > 0 else "✅ 正常"
            table_data.append({
                "科室编号": ds["department_id"],
                "科室名称": ds["department_name"],
                "设备数量": ds["equipment_count"],
                "设备总值": f"¥{ds['total_value']:,.2f}",
                "已过期": ds["overdue_count"],
                "30天内到期": ds["due_30_count"],
                "状态": status,
            })
        data_table(table_data, key="dept_stats_table")

        # 科室设备数量图表
        if table_data:
            chart_df = {
                "科室": [d["科室名称"] for d in table_data],
                "设备数量": [d["设备数量"] for d in table_data],
            }
            st.bar_chart(chart_df, x="科室", y="设备数量", horizontal=True)
    else:
        st.info("暂无科室数据")

    st.markdown("---")

    # ========== 供应商统计 ==========
    st.subheader("🏢 供应商统计")

    if consumables and suppliers:
        supplier_stats = calculate_supplier_stats(consumables, suppliers)

        metrics_row([
            ("供应商总数", f"{supplier_stats['total_suppliers']} 家", None),
            ("耗材种类", f"{supplier_stats['total_consumables']} 种", None),
        ])

        # 供应商详情表
        if supplier_stats["supplier_stats"]:
            supplier_table = []
            for ss in supplier_stats["supplier_stats"]:
                supplier_table.append({
                    "供应商编号": ss["supplier_id"],
                    "供应商名称": ss["supplier_name"],
                    "耗材种类": ss["consumable_count"],
                    "估算库存价值": f"¥{ss['estimated_value']:,.2f}",
                })
            data_table(supplier_table, key="supplier_stats_table")
    else:
        st.info("暂无供应商数据")

    st.markdown("---")

    # ========== 维保费用分析 ==========
    st.subheader("💰 维保费用分析")

    if maintenance_records:
        # 按维保类型统计
        type_stats: Dict[str, Dict[str, Any]] = {}
        for m in maintenance_records:
            mtype = m.maintenance_type or "未知"
            if mtype not in type_stats:
                type_stats[mtype] = {"count": 0, "total_cost": 0.0}
            type_stats[mtype]["count"] += 1
            type_stats[mtype]["total_cost"] += float(m.cost or 0)

        type_table = []
        for mtype, stats in type_stats.items():
            avg_cost = stats["total_cost"] / stats["count"] if stats["count"] > 0 else 0
            type_table.append({
                "维保类型": mtype,
                "维保次数": stats["count"],
                "总费用": f"¥{stats['total_cost']:,.2f}",
                "平均费用": f"¥{avg_cost:,.2f}",
            })

        data_table(type_table, key="maintenance_type_stats")

        # 维保费用趋势（按月份）
        monthly_stats: Dict[str, float] = {}
        for m in maintenance_records:
            try:
                date = datetime.strptime(m.maintenance_date, "%Y-%m-%d")
                month_key = date.strftime("%Y-%m")
                monthly_stats[month_key] = monthly_stats.get(month_key, 0) + float(m.cost or 0)
            except Exception:
                continue

        if monthly_stats:
            sorted_months = sorted(monthly_stats.keys())
            trend_data = {
                "月份": sorted_months,
                "维保费用": [monthly_stats[m] for m in sorted_months],
            }
            st.line_chart(trend_data, x="月份", y="维保费用")
    else:
        st.info("暂无维保记录数据")

    # ========== 导出统计报告 ==========
    st.markdown("---")
    if st.button("📥 导出统计报告"):
        report = _generate_stats_report(
            equipment_list,
            departments,
            consumables,
            suppliers,
            maintenance_records,
            maint_stats,
        )
        st.download_button(
            label="下载统计报告",
            data=report,
            file_name="统计概览报告.md",
            mime="text/markdown",
        )


def _generate_stats_report(
    equipment_list: List[Any],
    departments: List[Any],
    consumables: List[Any],
    suppliers: List[Any],
    maintenance_records: List[Any],
    maint_stats: Dict[str, Any],
) -> str:
    """生成统计报告

    Args:
        equipment_list: 设备列表
        departments: 科室列表
        consumables: 耗材列表
        suppliers: 供应商列表
        maintenance_records: 维保记录列表
        maint_stats: 维保统计

    Returns:
        str: Markdown 格式的报告
    """
    from datetime import datetime

    total_value = sum(eq.purchase_amount for eq in equipment_list)
    total_maintenance_cost = sum(float(m.cost or 0) for m in maintenance_records)

    lines = [
        "# 医疗设备生命周期统计概览",
        f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "\n---",
        "\n## 总体概况",
        f"\n- 设备总数: {maint_stats['total']} 台",
        f"- 设备总值: ¥{total_value:,.2f}",
        f"- 科室数量: {len(departments)} 个",
        f"- 供应商数量: {len(suppliers)} 家",
        f"- 耗材种类: {len(consumables)} 种",
        "\n## 维保状态",
        f"\n- ✅ 正常: {maint_stats['active']} 台",
        f"- ⚠️ 30天内到期: {maint_stats['due_30']} 台",
        f"- 🟡 90天内到期: {maint_stats['due_90']} 台",
        f"- 🔴 已过期: {maint_stats['overdue']} 台",
        "\n## 维保费用",
        f"\n- 维保总费用: ¥{total_maintenance_cost:,.2f}",
        f"- 平均维保费用: ¥{total_maintenance_cost / len(maintenance_records):,.2f}" if maintenance_records else "- 暂无维保记录",
    ]

    return "\n".join(lines)