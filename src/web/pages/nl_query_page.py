"""自然语言查询页面

提供自然语言查询接口，支持设备、维保、耗材、供应商等多种查询类型。
"""

from typing import Any, Dict
import streamlit as st

from src.loaders import LoaderFactory
from src.web.components import data_table


def load_nlp_engine(data_dir: str) -> "NaturalLanguageEngine":
    """加载自然语言引擎

    Args:
        data_dir: 数据目录路径

    Returns:
        NaturalLanguageEngine: 自然语言引擎实例
    """
    try:
        from src.nlp.engine import NaturalLanguageEngine
        return NaturalLanguageEngine()
    except Exception as e:
        st.warning(f"自然语言引擎初始化失败: {str(e)}")
        return None


def query_via_csv(query: str, data_dir: str) -> Dict[str, Any]:
    """通过 CSV 数据执行查询

    Args:
        query: 查询字符串
        data_dir: 数据目录路径

    Returns:
        Dict[str, Any]: 查询结果
    """
    # Local import to avoid circular dependency
    from src.nlp.intent import IntentClassifier, IntentType

    classifier = IntentClassifier()
    intent_result = classifier.classify(query)

    result = {
        "intent": intent_result.intent,
        "confidence": intent_result.confidence,
        "entities": intent_result.extracted_entities,
        "answer": "",
        "raw_results": None,
    }

    # 根据意图执行查询
    try:
        if intent_result.intent == IntentType.MAINTENANCE_DUE:
            days = intent_result.date_range or 90
            result["answer"] = _handle_maintenance_query_via_csv(data_dir, days)
            result["days"] = days

        elif intent_result.intent == IntentType.EQUIPMENT_BY_DEPT:
            dept = intent_result.extracted_entities.get("department", "")
            result["answer"] = _handle_department_query_via_csv(data_dir, dept)
            result["department"] = dept

        elif intent_result.intent == IntentType.CONSUMABLE_BY_MODEL:
            model = intent_result.extracted_entities.get("model", "")
            result["answer"] = _handle_consumable_query_via_csv(data_dir, model)
            result["model"] = model

        elif intent_result.intent == IntentType.SUPPLIER_BY_CONSUMABLE:
            consumable = intent_result.extracted_entities.get("consumable", "")
            result["answer"] = _handle_supplier_query_via_csv(data_dir, consumable)
            result["consumable"] = consumable

        elif intent_result.intent == IntentType.STATISTICS:
            result["answer"] = _handle_statistics_query_via_csv(data_dir)

        else:
            result["answer"] = _get_unknown_intent_message(query)

    except Exception as e:
        result["answer"] = f"查询执行失败: {str(e)}"

    return result


def _handle_maintenance_query_via_csv(data_dir: str, days: int) -> str:
    """通过 CSV 处理维保查询"""
    from datetime import datetime, timedelta

    equipment_loader = LoaderFactory.create_equipment_loader(data_dir)
    equipment_list = equipment_loader.load()

    today = datetime.now()
    target_date = today + timedelta(days=days)

    due_equipment = []
    for eq in equipment_list:
        try:
            expiry = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
            if expiry <= target_date:
                days_remaining = (expiry - today).days
                due_equipment.append({
                    "name": eq.name,
                    "equipment_id": eq.equipment_id,
                    "model": eq.model,
                    "department": eq.department,
                    "warranty_expiry": eq.warranty_expiry,
                    "days_remaining": days_remaining,
                    "is_overdue": days_remaining < 0,
                })
        except Exception:
            continue

    if not due_equipment:
        return f"查询 {days} 天内维保到期的设备：目前没有设备在 {days} 天内维保到期，设备状态良好。"

    overdue = [e for e in due_equipment if e["is_overdue"]]
    due_soon = [e for e in due_equipment if not e["is_overdue"]]

    parts = [f"查询 {days} 天内维保到期的设备，共找到 {len(due_equipment)} 台：\n"]

    if overdue:
        parts.append(f"\n【已过期】（{len(overdue)} 台）：")
        for e in overdue[:5]:
            parts.append(
                f"  • {e['name']}（编号：{e['equipment_id']}）- "
                f"已过期 {abs(e['days_remaining'])} 天，型号：{e['model']}，科室：{e['department']}"
            )
        if len(overdue) > 5:
            parts.append(f"  ... 还有 {len(overdue) - 5} 台已过期设备")

    if due_soon:
        parts.append(f"\n【即将到期】（{len(due_soon)} 台）：")
        for e in due_soon[:5]:
            parts.append(
                f"  • {e['name']}（编号：{e['equipment_id']}）- "
                f"剩余 {e['days_remaining']} 天到期，型号：{e['model']}，科室：{e['department']}"
            )
        if len(due_soon) > 5:
            parts.append(f"  ... 还有 {len(due_soon) - 5} 台即将到期设备")

    return "\n".join(parts)


def _handle_department_query_via_csv(data_dir: str, dept: str) -> str:
    """通过 CSV 处理科室查询"""
    equipment_loader = LoaderFactory.create_equipment_loader(data_dir)
    equipment_list = equipment_loader.load()

    if dept:
        filtered = [eq for eq in equipment_list if dept.lower() in eq.department.lower()]
    else:
        filtered = equipment_list

    if not filtered:
        return f"查询科室设备：未找到{' ' + dept + ' ' if dept else ''}的设备记录。"

    parts = [f"查询{' ' + dept + ' ' if dept else ''}设备，共找到 {len(filtered)} 台：\n"]
    for eq in filtered[:10]:
        parts.append(f"  • {eq.name}（编号：{eq.equipment_id}）- 型号：{eq.model}")

    if len(filtered) > 10:
        parts.append(f"  ... 还有 {len(filtered) - 10} 台设备")

    return "\n".join(parts)


def _handle_consumable_query_via_csv(data_dir: str, model: str) -> str:
    """通过 CSV 处理耗材查询"""
    consumable_loader = LoaderFactory.create_consumable_loader(data_dir)
    consumables = consumable_loader.load()

    if model:
        filtered = [c for c in consumables if model.lower() in c.equipment_model.lower()]
    else:
        filtered = consumables

    if not filtered:
        return f"查询{'型号 ' + model + ' ' if model else ''}耗材：未找到相关记录。"

    parts = [f"查询{'型号 ' + model + ' ' if model else ''}耗材，共找到 {len(filtered)} 种：\n"]
    for c in filtered[:10]:
        parts.append(f"  • {c.name}（编号：{c.consumable_id}）- 单位：{c.unit}，单价：¥{float(c.unit_price or 0):.2f}")

    if len(filtered) > 10:
        parts.append(f"  ... 还有 {len(filtered) - 10} 种耗材")

    return "\n".join(parts)


def _handle_supplier_query_via_csv(data_dir: str, consumable: str) -> str:
    """通过 CSV 处理供应商查询"""
    consumable_loader = LoaderFactory.create_consumable_loader(data_dir)
    consumables = consumable_loader.load()

    supplier_loader = LoaderFactory.create_supplier_loader(data_dir)
    suppliers = supplier_loader.load()

    if consumable:
        filtered_consumables = [c for c in consumables if consumable.lower() in c.name.lower()]
    else:
        filtered_consumables = consumables

    supplier_map = {s.supplier_id: s.name for s in suppliers}

    if not filtered_consumables:
        return f"查询耗材供应商：未找到{' ' + consumable + ' ' if consumable else ''}的供应商记录。"

    supplier_ids = set(c.supplier_id for c in filtered_consumables)
    supplier_names = [supplier_map.get(sid, sid) for sid in supplier_ids]

    parts = [f"查询{' ' + consumable + ' ' if consumable else ''}供应商，共找到 {len(supplier_names)} 家：\n"]
    for name in supplier_names[:10]:
        parts.append(f"  • {name}")

    return "\n".join(parts)


def _handle_statistics_query_via_csv(data_dir: str) -> str:
    """通过 CSV 处理统计查询"""
    from datetime import datetime

    equipment_loader = LoaderFactory.create_equipment_loader(data_dir)
    equipment_list = equipment_loader.load()

    today = datetime.now()
    overdue_count = 0
    due_30_count = 0
    due_90_count = 0

    for eq in equipment_list:
        try:
            expiry = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
            days_remaining = (expiry - today).days
            if days_remaining < 0:
                overdue_count += 1
            elif days_remaining <= 30:
                due_30_count += 1
            elif days_remaining <= 90:
                due_90_count += 1
        except Exception:
            continue

    parts = [
        "【设备维保统计概览】",
        f"  • 设备总数：{len(equipment_list)} 台",
        f"  • 已过期：{overdue_count} 台",
        f"  • 30 天内到期：{due_30_count} 台",
        f"  • 90 天内到期：{due_90_count} 台",
    ]

    if overdue_count > 0:
        parts.append(f"\n⚠️ 提醒：目前有 {overdue_count} 台设备已过维保期，建议尽快安排维保！")

    if due_30_count > 0:
        parts.append(f"📅 提示：{due_30_count} 台设备将在 30 天内维保到期，请提前准备。")

    return "\n".join(parts)


def _get_unknown_intent_message(query: str) -> str:
    """获取无法解析时的提示信息"""
    suggestions = [
        "我目前支持以下类型的查询：",
        "  • 维保查询：'哪些设备90天内维保到期'、'查看维保预警'",
        "  • 科室设备：'放射科有哪些设备'、'查询ICU的设备'",
        "  • 耗材追溯：'CT机使用哪些耗材'、'某型号用什么配件'",
        "  • 供应商查询：'注射器供应商是谁'、'哪家供应商提供...'",
        "  • 统计概览：'查看设备统计'、'维保情况汇总'",
        "",
        f"您刚才的查询是：'{query}'",
        "请尝试使用上述格式重新提问。",
    ]
    return "\n".join(suggestions)


def render_page():
    """渲染自然语言查询页面"""
    st.header("💬 自然语言查询")

    data_dir = st.session_state.get("data_dir", "data")

    # 查询输入
    st.subheader("输入查询")

    query_example = st.selectbox(
        "试试这些示例查询",
        options=[
            "",
            "哪些设备90天内维保到期",
            "放射科有哪些设备",
            "CT机使用哪些耗材",
            "注射器供应商是谁",
            "查看设备统计",
            "ICU的设备维保情况",
        ],
        key="nl_example_select",
    )

    query_input = st.text_input(
        "输入您的自然语言查询",
        value=query_example,
        placeholder="例如：哪些设备90天内维保到期",
        key="nl_query_input",
    )

    col1, col2 = st.columns([1, 4])
    with col1:
        submit_button = st.button("🔍 查询", type="primary", key="nl_submit")
    with col2:
        if st.button("🗑️ 清除", key="nl_clear"):
            st.session_state.nl_query_input = ""
            st.session_state.nl_example_select = ""
            st.rerun()

    st.markdown("---")

    # 查询处理
    if submit_button and query_input:
        with st.spinner("正在处理查询..."):
            result = query_via_csv(query_input, data_dir)

        # 显示意图信息
        st.subheader("📊 查询分析结果")

        intent_col1, intent_col2 = st.columns(2)
        with intent_col1:
            st.info(f"**识别意图:** {result['intent'].value if hasattr(result['intent'], 'value') else result['intent']}")
        with intent_col2:
            st.info(f"**置信度:** {result['confidence']:.2f}")

        # 显示提取的实体
        if result["entities"]:
            st.markdown("**提取的实体:**")
            for key, value in result["entities"].items():
                st.markdown(f"  - {key}: {value}")

        # 显示回答
        st.subheader("💡 查询结果")
        st.markdown(result["answer"])

        # 显示原始数据（如果有）
        if result.get("raw_results"):
            st.subheader("📋 原始数据")
            if isinstance(result["raw_results"], list):
                table_data = []
                for item in result["raw_results"][:20]:
                    if isinstance(item, dict):
                        table_data.append(item)
                    elif hasattr(item, "__dict__"):
                        table_data.append(item.__dict__)
                if table_data:
                    data_table(table_data, key="nl_raw_results")

    # 查询帮助
    st.markdown("---")
    with st.expander("📖 查询帮助"):
        st.markdown("""
        **支持的查询类型：**

        1. **维保预警查询**
           - 哪些设备90天内维保到期
           - 查看维保预警
           - 30天保养提醒

        2. **科室设备查询**
           - 放射科有哪些设备
           - 查询ICU的设备
           - 内科设备列表

        3. **耗材追溯查询**
           - CT机使用哪些耗材
           - MRI型号用什么配件
           - 某设备型号的耗材

        4. **供应商查询**
           - 注射器供应商是谁
           - 哪家供应商提供手套
           - 供应商产品列表

        5. **统计概览查询**
           - 查看设备统计
           - 维保情况汇总
           - 设备状态总览
        """)