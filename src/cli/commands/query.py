"""CLI query 子命令 - 查询知识图谱"""

import click


@click.command(name="query")
@click.option(
    "--dept",
    "department",
    default=None,
    help="按科室名称查询设备",
)
@click.option(
    "--equipment-id",
    default=None,
    help="按设备编号查询设备详情",
)
@click.option(
    "--equipment-model",
    "model",
    default=None,
    help="按设备型号查询耗材",
)
@click.option(
    "--supplier",
    default=None,
    help="按供应商名称查询耗材",
)
@click.option(
    "--all-equipment",
    is_flag=True,
    default=False,
    help="查询所有设备",
)
@click.pass_context
def query(
    ctx: click.Context,
    department: str,
    equipment_id: str,
    model: str,
    supplier: str,
    all_equipment: bool,
) -> None:
    """查询知识图谱中的设备、耗材、供应商等信息

    示例：
        kgctl query --dept 内科
        kgctl query --equipment-id EQ001
        kgctl query --equipment-model CT-2020
        kgctl query --supplier 医疗科技
    """
    from src.kg import get_queries

    formatter = ctx.obj["formatter"]

    try:
        queries = get_queries()

        # 优先级：equipment_id > department > model > supplier > all_equipment
        if equipment_id:
            equipment = queries.query_equipment_by_id(equipment_id)
            if equipment:
                data = {
                    "equipment_id": equipment.equipment_id,
                    "name": equipment.name,
                    "model": equipment.model,
                    "purchase_date": equipment.purchase_date,
                    "warranty_expiry": equipment.warranty_expiry,
                    "responsible_person": equipment.responsible_person,
                    "department": equipment.department,
                    "purchase_amount": equipment.purchase_amount,
                }
                formatter.print_equipment_list([data])
            else:
                formatter.print_warning(f"未找到设备编号为 {equipment_id} 的设备")

        elif department:
            equipment_list = queries.query_equipment_by_department(department)
            data = [
                {
                    "equipment_id": eq.equipment_id,
                    "name": eq.name,
                    "model": eq.model,
                    "department": eq.department,
                    "responsible_person": eq.responsible_person,
                    "warranty_expiry": eq.warranty_expiry,
                }
                for eq in equipment_list
            ]
            formatter.print_equipment_list(data)

        elif model:
            consumables = queries.query_consumables_by_equipment_model(model)
            data = [
                {
                    "consumable_id": c.consumable_id,
                    "name": c.name,
                    "equipment_model": c.equipment_model,
                    "unit": c.unit,
                    "unit_price": c.unit_price,
                    "supplier_id": c.supplier_id,
                }
                for c in consumables
            ]
            formatter.print_consumables(data)

        elif supplier:
            suppliers = queries.query_supplier_by_consumable(supplier)
            data = [
                {
                    "supplier_id": s.supplier_id,
                    "name": s.name,
                }
                for s in suppliers
            ]
            formatter.print_suppliers(data)

        elif all_equipment:
            equipment_list = queries.query_all_equipment()
            data = [
                {
                    "equipment_id": eq.equipment_id,
                    "name": eq.name,
                    "model": eq.model,
                    "department": eq.department,
                    "responsible_person": eq.responsible_person,
                    "warranty_expiry": eq.warranty_expiry,
                }
                for eq in equipment_list
            ]
            formatter.print_equipment_list(data)

        else:
            formatter.print_warning("请指定查询条件，使用 --help 查看可用选项")
            ctx.exit(1)

    except Exception as e:
        formatter.print_error(f"查询失败: {str(e)}")
        ctx.exit(1)
