"""CLI stats 子命令 - 显示图谱统计信息"""

import click


@click.command(name="stats")
@click.option(
    "--maintenance",
    is_flag=True,
    default=False,
    help="显示维保统计信息",
)
@click.option(
    "--departments",
    is_flag=True,
    default=False,
    help="显示科室设备统计",
)
@click.pass_context
def stats(ctx: click.Context, maintenance: bool, departments: bool) -> None:
    """显示知识图谱统计信息

    示例：
        kgctl stats              # 显示节点和关系统计
        kgctl stats --maintenance  # 显示维保统计
        kgctl stats --departments  # 显示科室统计
    """
    from src.kg import get_operations, get_queries

    formatter = ctx.obj["formatter"]

    try:
        operations = get_operations()

        # 基础统计：节点和关系
        if not maintenance and not departments:
            node_counts = operations.get_total_node_counts()
            relation_counts = operations.get_relation_count()

            formatter.print_stats({
                "nodes": node_counts,
                "relations": relation_counts,
            })

        # 维保统计
        if maintenance:
            queries = get_queries()
            maint_stats = queries.query_maintenance_statistics()

            formatter.print_stats({
                "maintenance": maint_stats,
            })

        # 科室统计
        if departments:
            queries = get_queries()
            dept_stats = queries.query_department_equipment_count()

            formatter.print_department_stats(dept_stats)

        ctx.exit(0)

    except Exception as e:
        formatter.print_error(f"获取统计信息失败: {str(e)}")
        ctx.exit(1)
