"""CLI build 子命令 - 构建知识图谱"""

import click


@click.command(name="build")
@click.option(
    "--data-dir",
    default=None,
    help="CSV 数据文件目录（覆盖全局 --data-dir）",
)
@click.option(
    "--no-clear",
    is_flag=True,
    default=False,
    help="不清空现有图谱（增量构建）",
)
@click.pass_context
def build(ctx: click.Context, data_dir: str, no_clear: bool) -> None:
    """从 CSV 数据构建知识图谱

    完整流程：加载数据 → 清空图谱 → 创建节点 → 创建关系

    示例：
        kgctl build --data data/
        kgctl build --no-clear  # 增量构建
    """
    from src.pipelines.build_graph import build_full_graph

    formatter = ctx.obj["formatter"]
    data_dir = data_dir or ctx.obj["data_dir"]

    formatter.print_info(f"开始构建图谱，数据目录: {data_dir}")

    try:
        result = build_full_graph(
            data_dir=data_dir,
            clear_existing=not no_clear,
        )

        result_dict = result.to_dict() if hasattr(result, "to_dict") else result
        formatter.print_build_result(result_dict)

        if result.success if hasattr(result, "success") else result_dict.get("success"):
            ctx.exit(0)
        else:
            ctx.exit(1)

    except Exception as e:
        formatter.print_error(f"图谱构建失败: {str(e)}")
        ctx.exit(1)
