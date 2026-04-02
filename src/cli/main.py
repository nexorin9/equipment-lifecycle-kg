"""CLI 主入口 - Click 根命令"""

import os
import sys
from typing import Any, Dict, Optional

import click
from dotenv import load_dotenv

from src.cli.formatter import get_formatter

# 加载 .env 文件
load_dotenv()


@click.group()
@click.option(
    "--neo4j-uri",
    envvar="NEO4J_URI",
    default=None,
    help="Neo4j 连接 URI（如 bolt://localhost:7687）",
)
@click.option(
    "--neo4j-user",
    envvar="NEO4J_USER",
    default=None,
    help="Neo4j 用户名",
)
@click.option(
    "--neo4j-password",
    envvar="NEO4J_PASSWORD",
    default=None,
    help="Neo4j 密码",
)
@click.option(
    "--data-dir",
    default="data",
    help="CSV 数据文件目录（相对于项目根目录）",
)
@click.option(
    "--output-format",
    type=click.Choice(["table", "json"], case_sensitive=False),
    default="table",
    help="输出格式：table（表格）或 json",
)
@click.pass_context
def cli(
    ctx: click.Context,
    neo4j_uri: Optional[str],
    neo4j_user: Optional[str],
    neo4j_password: Optional[str],
    data_dir: str,
    output_format: str,
) -> None:
    """医疗设备生命周期知识图谱 CLI 工具

    支持从 CSV 数据构建知识图谱、查询设备信息、维保预警、耗材追溯等。
    """
    # 将参数存储在上下文中，供子命令使用
    ctx.ensure_object(dict)

    # 确定项目根目录
    if getattr(sys, "frozen", False):
        # 如果是打包后的可执行文件，使用可执行文件所在目录
        project_root = os.path.dirname(sys.executable)
    else:
        # 如果是源码运行，使用 src/cli 的父目录
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    ctx.obj["neo4j_uri"] = neo4j_uri
    ctx.obj["neo4j_user"] = neo4j_user
    ctx.obj["neo4j_password"] = neo4j_password
    ctx.obj["data_dir"] = os.path.join(project_root, data_dir)
    ctx.obj["output_format"] = output_format
    ctx.obj["project_root"] = project_root
    ctx.obj["formatter"] = get_formatter(output_format)

    # 配置 Neo4j 连接（如果提供了参数）
    if neo4j_uri or neo4j_user or neo4j_password:
        from src.kg.config import Neo4jConfig, set_config

        config_params: Dict[str, Any] = {}
        if neo4j_uri:
            config_params["uri"] = neo4j_uri
        if neo4j_user:
            config_params["username"] = neo4j_user
        if neo4j_password:
            config_params["password"] = neo4j_password

        if config_params:
            config = Neo4jConfig.from_env()
            for key, value in config_params.items():
                setattr(config, key, value)
            set_config(config)


# 导入子命令（延迟导入避免循环依赖）
def _import_subcommands():
    from src.cli.commands.build import build
    from src.cli.commands.query import query
    from src.cli.commands.reset import reset
    from src.cli.commands.stats import stats
    from src.cli.commands.alert import alert
    from src.cli.commands.nl import nl

    return [build, query, reset, stats, alert, nl]


# 注册子命令
_subcommands = _import_subcommands()
for subcommand in _subcommands:
    cli.add_command(subcommand)


if __name__ == "__main__":
    cli()
