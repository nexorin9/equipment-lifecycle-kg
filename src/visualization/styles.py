"""图谱样式配置 - 节点颜色、大小、边宽度"""

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class NodeStyle:
    """节点样式配置"""

    color: str  # 背景颜色
    border_color: str  # 边框颜色
    size: int  # 节点大小
    font_size: int  # 字体大小
    font_color: str  # 字体颜色
    shape: str  # 形状: "dot", "square", "triangle", "diamond", "star"
    label_alignment: str = "center"  # 标签对齐方式


@dataclass
class EdgeStyle:
    """边样式配置"""

    color: str  # 边颜色
    width: float  # 边宽度
    font_size: int  # 字体大小
    font_color: str  # 字体颜色
    arrows: str  # 箭头方向: "to", "from", "both", ""


class GraphStyles:
    """图谱样式配置类

    定义各类节点的默认样式和颜色方案。
    """

    # 节点类型样式映射
    NODE_STYLES: Dict[str, NodeStyle] = {
        "Equipment": NodeStyle(
            color="#4ECDC4",
            border_color="#26A69A",
            size=25,
            font_size=12,
            font_color="#FFFFFF",
            shape="dot",
        ),
        "Maintenance": NodeStyle(
            color="#FF6B6B",
            border_color="#EE5A5A",
            size=15,
            font_size=10,
            font_color="#FFFFFF",
            shape="dot",
        ),
        "Consumable": NodeStyle(
            color="#95E1D3",
            border_color="#7FCDBB",
            size=18,
            font_size=11,
            font_color="#2C3E50",
            shape="square",
        ),
        "Supplier": NodeStyle(
            color="#F9CA24",
            border_color="#F39C12",
            size=20,
            font_size=11,
            font_color="#2C3E50",
            shape="diamond",
        ),
        "Contract": NodeStyle(
            color="#DDA0DD",
            border_color="#BA55D3",
            size=16,
            font_size=10,
            font_color="#FFFFFF",
            shape="square",
        ),
        "Department": NodeStyle(
            color="#74B9FF",
            border_color="#0984E3",
            size=30,
            font_size=14,
            font_color="#FFFFFF",
            shape="star",
        ),
    }

    # 关系类型样式映射
    EDGE_STYLES: Dict[str, EdgeStyle] = {
        "BELONGS_TO": EdgeStyle(
            color="#636E72",
            width=2.0,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
        "LOCATED_AT": EdgeStyle(
            color="#636E72",
            width=1.5,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
        "USES": EdgeStyle(
            color="#00B894",
            width=2.5,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
        "HAS_MAINTENANCE": EdgeStyle(
            color="#E17055",
            width=2.0,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
        "MAINTAINS": EdgeStyle(
            color="#FDCB6E",
            width=2.0,
            font_size=10,
            font_color="#2C3E50",
            arrows="from",
        ),
        "SUPPLIES": EdgeStyle(
            color="#00CEC9",
            width=2.5,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
        "PROVIDED_BY": EdgeStyle(
            color="#FD79A8",
            width=2.0,
            font_size=10,
            font_color="#2C3E50",
            arrows="from",
        ),
        "HAS_CONTRACT": EdgeStyle(
            color="#A29BFE",
            width=2.0,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
        "COVERS": EdgeStyle(
            color="#DFE6E9",
            width=1.5,
            font_size=10,
            font_color="#2C3E50",
            arrows="to",
        ),
    }

    # 默认节点样式（未知类型时使用）
    DEFAULT_NODE_STYLE = NodeStyle(
        color="#B2BEC3",
        border_color="#636E72",
        size=15,
        font_size=10,
        font_color="#FFFFFF",
        shape="dot",
    )

    # 默认边样式（未知类型时使用）
    DEFAULT_EDGE_STYLE = EdgeStyle(
        color="#B2BEC3",
        width=1.0,
        font_size=9,
        font_color="#636E72",
        arrows="",
    )

    @classmethod
    def get_node_style(cls, node_label: str) -> NodeStyle:
        """获取指定节点类型的样式

        Args:
            node_label: 节点标签（如 "Equipment"）

        Returns:
            NodeStyle: 节点样式配置
        """
        return cls.NODE_STYLES.get(node_label, cls.DEFAULT_NODE_STYLE)

    @classmethod
    def get_edge_style(cls, relation_type: str) -> EdgeStyle:
        """获取指定关系类型的样式

        Args:
            relation_type: 关系类型（如 "BELONGS_TO"）

        Returns:
            EdgeStyle: 边样式配置
        """
        return cls.EDGE_STYLES.get(relation_type, cls.DEFAULT_EDGE_STYLE)

    @classmethod
    def get_node_style_dict(cls, node_label: str) -> Dict[str, Any]:
        """获取节点样式的字典格式（用于 pyvis）

        Args:
            node_label: 节点标签

        Returns:
            Dict: pyvis 兼容的节点样式字典
        """
        style = cls.get_node_style(node_label)
        return {
            "color": {
                "background": style.color,
                "border": style.border_color,
                "highlight": {"background": style.color, "border": style.border_color},
                "hover": {"background": style.color, "border": style.border_color},
            },
            "size": style.size,
            "font": {
                "color": style.font_color,
                "size": style.font_size,
                "face": "arial",
            },
            "shape": style.shape,
            "labelAlignment": style.label_alignment,
        }

    @classmethod
    def get_edge_style_dict(cls, relation_type: str) -> Dict[str, Any]:
        """获取边样式的字典格式（用于 pyvis）

        Args:
            relation_type: 关系类型

        Returns:
            Dict: pyvis 兼容的边样式字典
        """
        style = cls.get_edge_style(relation_type)
        return {
            "color": {
                "color": style.color,
                "highlight": style.color,
                "hover": style.color,
                "inherit": False,
            },
            "width": style.width,
            "font": {
                "color": style.font_color,
                "size": style.font_size,
                "face": "arial",
            },
            "arrows": style.arrows,
        }


# 全局样式实例
styles = GraphStyles()