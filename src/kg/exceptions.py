"""知识图谱自定义异常类"""


class KGError(Exception):
    """知识图谱基础异常类"""

    def __init__(self, message: str, details: str = None):
        self.message = message
        self.details = details
        super().__init__(self.message)


class KGConnectionError(KGError):
    """Neo4j 连接异常

    当无法连接到 Neo4j 数据库或连接断开时抛出。
    """

    def __init__(self, message: str = "无法连接到 Neo4j 数据库", details: str = None):
        super().__init__(message, details)


class KGQueryError(KGError):
    """Cypher 查询执行异常

    当 Cypher 查询执行失败时抛出，包括语法错误和运行时错误。
    """

    def __init__(self, message: str = "Cypher 查询执行失败", details: str = None):
        super().__init__(message, details)


class KGValidationError(KGError):
    """数据验证异常

    当输入数据不符合知识图谱模型要求时抛出。
    """

    def __init__(self, message: str = "数据验证失败", details: str = None):
        super().__init__(message, details)


class KGNodeNotFoundError(KGError):
    """节点未找到异常"""

    def __init__(self, node_type: str, identifier: str):
        super().__init__(
            message=f"未找到 {node_type} 节点: {identifier}",
            details=f"节点类型: {node_type}, 标识符: {identifier}",
        )


class KGRelationError(KGError):
    """关系操作异常"""

    def __init__(self, message: str = "关系操作失败", details: str = None):
        super().__init__(message, details)
