"""Neo4j 配置管理 - 支持从环境变量和 .env 文件读取配置"""

import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

# 尝试加载 .env 文件
load_dotenv()


@dataclass
class Neo4jConfig:
    """Neo4j 连接配置"""

    uri: str
    username: str
    password: str
    database: str = "neo4j"
    max_connection_lifetime: int = 3600
    max_connection_pool_size: int = 50
    connection_acquisition_timeout: int = 60
    max_retry_time: int = 30

    @classmethod
    def from_env(cls, prefix: str = "NEO4J") -> "Neo4jConfig":
        """从环境变量读取配置

        环境变量格式:
        - {PREFIX}_URI (默认: NEO4J_URI)
        - {PREFIX}_USER (默认: NEO4J_USER)
        - {PREFIX}_PASSWORD (默认: NEO4J_PASSWORD)
        - {PREFIX}_DATABASE (默认: NEO4J_DATABASE)
        """
        uri = os.getenv(f"{prefix}_URI", "bolt://localhost:7687")
        username = os.getenv(f"{prefix}_USER", "neo4j")
        password = os.getenv(f"{prefix}_PASSWORD", "password")
        database = os.getenv(f"{prefix}_DATABASE", "neo4j")

        return cls(
            uri=uri,
            username=username,
            password=password,
            database=database,
        )

    @classmethod
    def from_dict(cls, config: dict) -> "Neo4jConfig":
        """从字典创建配置"""
        return cls(
            uri=config.get("uri", "bolt://localhost:7687"),
            username=config.get("username", "neo4j"),
            password=config.get("password", "password"),
            database=config.get("database", "neo4j"),
            max_connection_lifetime=config.get("max_connection_lifetime", 3600),
            max_connection_pool_size=config.get("max_connection_pool_size", 50),
            connection_acquisition_timeout=config.get(
                "connection_acquisition_timeout", 60
            ),
            max_retry_time=config.get("max_retry_time", 30),
        )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "uri": self.uri,
            "username": self.username,
            "password": self.password,
            "database": self.database,
            "max_connection_lifetime": self.max_connection_lifetime,
            "max_connection_pool_size": self.max_connection_pool_size,
            "connection_acquisition_timeout": self.connection_acquisition_timeout,
            "max_retry_time": self.max_retry_time,
        }


# 全局配置实例（延迟初始化）
_config: Optional[Neo4jConfig] = None


def get_config() -> Neo4jConfig:
    """获取全局配置实例"""
    global _config
    if _config is None:
        _config = Neo4jConfig.from_env()
    return _config


def set_config(config: Neo4jConfig) -> None:
    """设置全局配置实例"""
    global _config
    _config = config