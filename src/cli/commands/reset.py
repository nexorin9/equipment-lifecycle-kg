"""CLI reset 子命令 - 重置知识图谱"""

import click


@click.command(name="reset")
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="跳过确认直接重置",
)
@click.pass_context
def reset(ctx: click.Context, force: bool) -> None:
    """重置知识图谱，删除所有节点和关系

    示例：
        kgctl reset        # 交互式确认
        kgctl reset --force  # 直接重置
    """
    from src.pipelines.reset_graph import reset_graph

    formatter = ctx.obj["formatter"]

    if not force:
        if not click.confirm("确定要重置知识图谱吗？这将删除所有节点和关系。"):
            formatter.print_info("已取消重置操作")
            ctx.exit(0)

    formatter.print_info("正在重置图谱...")

    try:
        result = reset_graph(confirm=True)

        if result.get("success"):
            formatter.print_success(result.get("message", "图谱重置成功"))
            ctx.exit(0)
        else:
            formatter.print_error(result.get("message", "图谱重置失败"))
            ctx.exit(1)

    except Exception as e:
        formatter.print_error(f"图谱重置失败: {str(e)}")
        ctx.exit(1)
