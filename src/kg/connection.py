"""Neo4j 连接管理模块 - 提供连接池和连接管理功能"""

from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Generator

from neo4j import (
    GraphDatabase,
    Driver,
    Session,
    Transaction,
)
from neo4j.exceptions import (
    ServiceUnavailable,
    AuthError,
    CypherSyntaxError,
    TransactionError,
)

from src.kg.config import Neo4jConfig, get_config
from src.kg.exceptions import KGConnectionError, KGQueryError


class Neo4jConnection:
    """Neo4j 连接管理器

    提供 Neo4j 数据库的连接管理、查询执行和事务处理功能。
    支持连接池管理，自动处理连接生命周期。
    """

    def __init__(self, config: Optional[Neo4jConfig] = None):
        """初始化连接管理器

        Args:
            config: Neo4j 配置，若为 None 则从环境变量读取
        """
        self._config = config or get_config()
        self._driver: Optional[Driver] = None

    @property
    def config(self) -> Neo4jConfig:
        """获取配置"""
        return self._config

    @property
    def is_connected(self) -> bool:
        """检查是否已建立连接"""
        return self._driver is not None

    def connect(self) -> None:
        """建立与 Neo4j 的连接"""
        if self._driver is not None:
            return

        try:
            self._driver = GraphDatabase.driver(
                self._config.uri,
                auth=(self._config.username, self._config.password),
                max_connection_lifetime=self._config.max_connection_lifetime,
                max_connection_pool_size=self._config.max_connection_pool_size,
                connection_acquisition_timeout=self._config.connection_acquisition_timeout,
                max_retry_time=self._config.max_retry_time,
            )
        except AuthError as e:
            raise KGConnectionError(
                message="Neo4j 认证失败",
                details=f"请检查用户名和密码是否正确: {str(e)}",
            )
        except ServiceUnavailable as e:
            raise KGConnectionError(
                message="Neo4j 服务不可用",
                details=f"请检查 Neo4j 服务是否启动，或 URI 是否正确: {str(e)}",
            )
        except Exception as e:
            raise KGConnectionError(
                message="连接 Neo4j 时发生未知错误",
                details=str(e),
            )

    def close(self) -> None:
        """关闭连接"""
        if self._driver is not None:
            self._driver.close()
            self._driver = None

    def verify_connectivity(self) -> bool:
        """验证连接是否正常

        Returns:
            bool: 连接正常返回 True，否则返回 False
        """
        if self._driver is None:
            return False
        try:
            self._driver.verify_connectivity()
            return True
        except Exception:
            return False

    def get_session(self, **kwargs) -> Session:
        """获取一个新的会话

        Args:
            **kwargs: 传递给 neo4j.Session 的参数

        Returns:
            Session: Neo4j 会话对象
        """
        if self._driver is None:
            self.connect()
        return self._driver.session(**kwargs)

    @contextmanager
    def session(self, **kwargs) -> Generator[Session, None, None]:
        """上下文管理器方式的会话

        Args:
            **kwargs: 传递给 neo4j.Session 的参数

        Yields:
            Session: Neo4j 会话对象
        """
        session = self.get_session(**kwargs)
        try:
            yield session
        finally:
            session.close()

    @contextmanager
    def transaction(
        self, writable: bool = True, **kwargs
    ) -> Generator[Transaction, None, None]:
        """上下文管理器方式的事务

        Args:
            writable: 是否为写事务，默认 True
            **kwargs: 传递给 session 的参数

        Yields:
            Transaction: Neo4j 事务对象
        """
        with self.session() as session:
            if writable:
                tx = session.begin_transaction()
            else:
                tx = session.begin_transaction(read_only=True)
            try:
                yield tx
                tx.commit()
            except Exception:
                tx.rollback()
                raise
            finally:
                tx.close()

    def execute_query(
        self,
        cypher: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
        **kwargs,
    ) -> List[Dict[str, Any]]:
        """执行 Cypher 查询并返回结果

        Args:
            cypher: Cypher 查询语句
            parameters: 查询参数
            database: 数据库名称，若为 None 则使用配置中的默认数据库
            **kwargs: 传递给 session 的参数

        Returns:
            List[Dict[str, Any]]: 查询结果列表，每条记录为一个字典

        Raises:
            KGQueryError: 查询执行失败时抛出
        """
        db = database or self._config.database

        try:
            with self.session(database=db) as session:
                result = session.run(cypher, parameters or {})
                records = [dict(record) for record in result]
                result.consume()
                return records
        except CypherSyntaxError as e:
            raise KGQueryError(
                message="Cypher 语法错误",
                details=f"查询: {cypher}\n错误: {str(e)}",
            )
        except TransactionError as e:
            raise KGQueryError(
                message="事务执行错误",
                details=str(e),
            )
        except Exception as e:
            raise KGQueryError(
                message="查询执行失败",
                details=str(e),
            )

    def execute_write(
        self,
        cypher: str,
        parameters: Optional[Dict[str, Any]] = None,
        database: Optional[str] = None,
    ) -> Dict[str, Any]:
        """执行写查询并返回统计信息

        Args:
            cypher: Cypher 写语句
            parameters: 查询参数
            database: 数据库名称

        Returns:
            Dict[str, Any]: 包含查询统计信息的字典
        """
        db = database or self._config.database

        try:
            with self.session(database=db) as session:
                result = session.run(cypher, parameters or {})
                summary = result.consume()
                return {
                    "counters": summary.counters,
                    "query": summary.query,
                    "parameters": summary.parameters,
                }
        except Exception as e:
            raise KGQueryError(
                message="写查询执行失败",
                details=str(e),
            )

    def __enter__(self) -> "Neo4jConnection":
        """上下文管理器入口"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """上下文管理器出口"""
        self.close()


# 全局连接实例
_connection: Optional[Neo4jConnection] = None


def get_connection(config: Optional[Neo4jConfig] = None) -> Neo4jConnection:
    """获取全局连接实例（单例模式）

    Args:
        config: Neo4j 配置，若为 None 则使用已存在的实例或从环境变量创建

    Returns:
        Neo4jConnection: 连接实例
    """
    global _connection
    if _connection is None:
        _connection = Neo4jConnection(config)
    return _connection


def close_connection() -> None:
    """关闭全局连接"""
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None