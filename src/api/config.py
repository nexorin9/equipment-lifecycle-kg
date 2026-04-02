"""API 服务配置模块"""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class APIConfig(BaseSettings):
    """API 服务配置

    从环境变量或 .env 文件读取配置。
    """

    host: str = Field(default="0.0.0.0", description="API 服务监听地址")
    port: int = Field(default=8000, description="API 服务监听端口")
    debug: bool = Field(default=False, description="调试模式")
    title: str = Field(default="医疗设备生命周期知识图谱 API", description="API 标题")
    description: str = Field(
        default="提供设备台账、维保预警、耗材追溯、供应商查询等 RESTful 接口",
        description="API 描述",
    )
    version: str = Field(default="1.0.0", description="API 版本")

    # Neo4j 配置（复用全局配置）
    neo4j_uri: Optional[str] = Field(default=None, description="Neo4j URI")
    neo4j_user: Optional[str] = Field(default=None, description="Neo4j 用户名")
    neo4j_password: Optional[str] = Field(default=None, description="Neo4j 密码")

    # 数据目录配置
    data_dir: Optional[str] = Field(default=None, description="CSV 数据目录")

    class Config:
        env_prefix = "API_"
        extra = "ignore"


# 全局配置实例
_config: Optional[APIConfig] = None


def get_config() -> APIConfig:
    """获取全局 API 配置实例

    Returns:
        APIConfig: API 配置实例
    """
    global _config
    if _config is None:
        _config = APIConfig()
    return _config


def update_config(**kwargs) -> None:
    """更新全局配置

    Args:
        **kwargs: 配置项关键字参数
    """
    global _config
    if _config is None:
        _config = APIConfig()
    for key, value in kwargs.items():
        if hasattr(_config, key):
            setattr(_config, key, value)
