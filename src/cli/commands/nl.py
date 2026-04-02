"""CLI nl 子命令 - 自然语言查询"""

import re

import click


@click.command(name="nl")
@click.option(
    "--query",
    "-q",
    required=True,
    help="自然语言查询语句",
)
@click.pass_context
def nl(ctx: click.Context, query: str) -> None:
    """使用自然语言查询知识图谱

    示例：
        kgctl nl --query "哪些设备90天内维保到期"
        kgctl nl --query "某型号设备使用哪些耗材及供应商"
        kgctl nl -q "内科有哪些设备"

    支持的查询模式：
        - 按科室查询设备：包含"科室"或"哪些设备在..."的查询
        - 维保到期预警：包含"维保到期"、"维保"、"保修"等关键词
        - 耗材追溯：包含"耗材"的查询
        - 供应商查询：包含"供应商"的查询
    """
    from src.kg import get_queries

    formatter = ctx.obj["formatter"]

    try:
        # 尝试导入 NLP 模块（如果可用）
        try:
            from src.nlp.engine import NaturalLanguageEngine
            engine = NaturalLanguageEngine()
            result = engine.query(query)
            formatter.print_nl_result(query, result)
            ctx.exit(0)
        except ImportError:
            pass  # NLP 模块未实现，使用简单的关键词匹配

        # 简单的关键词匹配实现
        queries = get_queries()
        result_text = ""

        # 提取天数
        days_match = re.search(r"(\d+)\s*[天内]", query)
        days = int(days_match.group(1)) if days_match else 90

        # 维保到期查询
        maintenance_keywords = ["维保到期", "维保", "保修", "质保", "维护", "维修"]
        if any(kw in query for kw in maintenance_keywords):
            if "哪些设备" in query or "什么设备" in query or "哪个设备" in query:
                alerts = queries.query_maintenance_due_within_days(days)
                if alerts:
                    lines = [f"以下设备将在 {days} 天内维保到期："]
                    for alert in alerts:
                        lines.append(
                            f"  - {alert.get('equipment_name', '未知')} "
                            f"（型号：{alert.get('model', '未知')}，"
                            f"到期：{alert.get('warranty_expiry', '未知')}）"
                        )
                    result_text = "\n".join(lines)
                else:
                    result_text = f"没有设备在 {days} 天内维保到期。"

        # 科室查询
        elif "科室" in query or ("哪些设备" in query and "在" in query):
            # 尝试提取科室名称
            dept_match = re.search(r"在(.+?)(?:科室|部门)", query)
            if dept_match:
                dept_name = dept_match.group(1).strip()
            else:
                # 尝试匹配"XX科"
                dept_match = re.search(r"(.+?科)", query)
                if dept_match:
                    dept_name = dept_match.group(1).strip()
                else:
                    dept_name = ""

            if dept_name:
                equipment_list = queries.query_equipment_by_department(dept_name)
                if equipment_list:
                    lines = [f"{dept_name}的设备："]
                    for eq in equipment_list:
                        lines.append(
                            f"  - {eq.name}（型号：{eq.model}，"
                            f"责任人：{eq.responsible_person}）"
                        )
                    result_text = "\n".join(lines)
                else:
                    result_text = f"未找到 {dept_name} 的设备。"

        # 耗材追溯查询
        elif "耗材" in query:
            model_match = re.search(r"[型型号]?\s*[为:]?\s*(\S+)", query)
            if model_match:
                model = model_match.group(1)
                consumables = queries.query_consumables_by_equipment_model(model)
                if consumables:
                    lines = [f"{model} 型号设备使用的耗材："]
                    for c in consumables:
                        lines.append(
                            f"  - {c.name}（单位：{c.unit}，"
                            f"单价：{c.unit_price}元，供应商编号：{c.supplier_id}）"
                        )
                    result_text = "\n".join(lines)
                else:
                    result_text = f"未找到 {model} 型号设备使用的耗材。"

        # 供应商查询
        elif "供应商" in query or "供货商" in query:
            if "耗材" in query:
                # 提取耗材名称
                consumable_match = re.search(r"(.+?)的?供应商", query)
                if consumable_match:
                    consumable_name = consumable_match.group(1).strip()
                    suppliers = queries.query_supplier_by_consumable(consumable_name)
                    if suppliers:
                        lines = [f"提供 {consumable_name} 的供应商："]
                        for s in suppliers:
                            lines.append(f"  - {s.name}（编号：{s.supplier_id}）")
                        result_text = "\n".join(lines)
                    else:
                        result_text = f"未找到提供 {consumable_name} 的供应商。"

        # 无法理解的查询
        if not result_text:
            result_text = (
                "抱歉，我无法理解您的查询。\n"
                "支持的查询示例：\n"
                "  - 哪些设备90天内维保到期\n"
                "  - 内科有哪些设备\n"
                "  - CT-2020型号使用哪些耗材\n"
                "  - 注射器有哪些供应商"
            )

        formatter.print_nl_result(query, result_text)
        ctx.exit(0)

    except Exception as e:
        formatter.print_error(f"自然语言查询失败: {str(e)}")
        ctx.exit(1)
