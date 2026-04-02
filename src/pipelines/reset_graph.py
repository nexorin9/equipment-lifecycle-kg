"""重置知识图谱模块"""

from typing import Dict, Any
from src.kg import get_operations
from src.kg.exceptions import KGQueryError


def reset_graph(confirm: bool = True) -> Dict[str, Any]:
    """重置知识图谱，删除所有节点和关系

    Args:
        confirm: 是否需要确认（用于 CLI 交互）

    Returns:
        Dict[str, Any]: 重置结果，包含 success, deleted_count, message
    """
    if not confirm:
        return {
            "success": False,
            "deleted_count": 0,
            "message": "重置已取消（confirm=False）",
        }

    try:
        operations = get_operations()
        deleted_count = operations.delete_all_nodes()

        return {
            "success": True,
            "deleted_count": deleted_count,
            "message": f"图谱重置成功，删除了 {deleted_count} 个节点",
        }

    except KGQueryError as e:
        return {
            "success": False,
            "deleted_count": 0,
            "message": f"图谱重置失败: {str(e)}",
        }
    except Exception as e:
        return {
            "success": False,
            "deleted_count": 0,
            "message": f"图谱重置失败（未知错误）: {str(e)}",
        }