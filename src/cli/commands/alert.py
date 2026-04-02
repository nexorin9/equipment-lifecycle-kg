"""CLI alert 子命令 - 生成维保到期提醒"""

import click


@click.command(name="alert")
@click.option(
    "--days",
    type=int,
    default=90,
    help="提前多少天预警（默认 90）",
)
@click.option(
    "--overdue",
    is_flag=True,
    default=False,
    help="显示已过期的维保",
)
@click.option(
    "--all",
    "show_all",
    is_flag=True,
    default=False,
    help="显示所有维保状态",
)
@click.pass_context
def alert(
    ctx: click.Context,
    days: int,
    overdue: bool,
    show_all: bool,
) -> None:
    """生成维保到期提醒列表

    示例：
        kgctl alert --days 30    # 30天内到期预警
        kgctl alert --overdue    # 已过期设备
        kgctl alert --all        # 显示所有状态
    """
    from src.kg import get_queries

    formatter = ctx.obj["formatter"]

    try:
        queries = get_queries()

        if overdue:
            # 显示已过期的维保
            alerts = queries.query_overdue_maintenance()
            formatter.print_maintenance_alerts(
                alerts,
                title="已过期维保设备",
            )

        elif show_all:
            # 显示所有维保状态
            formatter.print_info("维保状态概览：")

            # 获取统计数据
            maint_stats = queries.query_maintenance_statistics()
            formatter.print_stats({"maintenance": maint_stats})

            # 显示即将到期的设备
            upcoming = queries.query_maintenance_due_within_days(days)
            formatter.print_maintenance_alerts(
                upcoming,
                title=f"即将到期设备（{days}天内）",
            )

        else:
            # 默认：显示指定天数内到期的设备
            alerts = queries.query_maintenance_due_within_days(days)
            formatter.print_maintenance_alerts(
                alerts,
                title=f"维保到期预警（{days}天内）",
            )

        ctx.exit(0)

    except Exception as e:
        formatter.print_error(f"获取维保预警失败: {str(e)}")
        ctx.exit(1)
