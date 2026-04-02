"""知识图谱健康检查模块"""

from dataclasses import dataclass
from typing import Optional

from src.kg.connection import Neo4jConnection, get_connection
from src.kg.exceptions import KGConnectionError


@dataclass
class HealthStatus:
    """健康状态"""

    healthy: bool
    connected: bool
    message: str
    version: Optional[str] = None
    database: Optional[str] = None


def health_check(connection: Optional[Neo4jConnection] = None) -> HealthStatus:
    """检查 Neo4j 连接健康状态

    Args:
        connection: Neo4j 连接实例，若为 None 则使用全局连接

    Returns:
        HealthStatus: 健康状态对象
    """
    conn = connection or get_connection()

    # 先检查驱动是否存在
    if not conn.is_connected:
        try:
            conn.connect()
        except KGConnectionError as e:
            return HealthStatus(
                healthy=False,
                connected=False,
                message=f"连接失败: {e.message}",
            )

    # 验证连接
    if not conn.verify_connectivity():
        return HealthStatus(
            healthy=False,
            connected=False,
            message="连接验证失败",
        )

    # 获取数据库信息
    try:
        result = conn.execute_query(
            "CALL dbms.components() YIELD name, versions, edition "
            "RETURN name, versions, edition"
        )
        if result:
            component = result[0]
            version = (
                component.get("versions", ["未知"])[0]
                if component.get("versions")
                else "未知"
            )
            edition = component.get("edition", "未知")

            return HealthStatus(
                healthy=True,
                connected=True,
                message=f"Neo4j {edition} Edition {version} 运行正常",
                version=version,
                database=conn.config.database,
            )
    except Exception as e:
        return HealthStatus(
            healthy=False,
            connected=True,
            message=f"获取数据库信息失败: {str(e)}",
        )

    return HealthStatus(
        healthy=True,
        connected=True,
        message="Neo4j 连接正常",
        database=conn.config.database,
    )


def is_healthy(connection: Optional[Neo4jConnection] = None) -> bool:
    """快速检查是否健康

    Args:
        connection: Neo4j 连接实例

    Returns:
        bool: 健康返回 True，否则返回 False
    """
    return health_check(connection).healthy