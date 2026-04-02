"""数据模型基类"""

from typing import Dict, Any
from datetime import datetime


class BaseModel:
    """通用数据类基类，提供 from_dict 等通用方法"""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BaseModel":
        """
        从字典创建模型实例
        仅使用字典中存在的键，忽略多余字段
        """
        return cls(**{k: v for k, v in data.items() if k in cls.get_fields()})

    @classmethod
    def get_fields(cls) -> list:
        """获取模型所有字段名"""
        import inspect
        sig = inspect.signature(cls.__init__)
        return list(sig.parameters.keys())

    @classmethod
    def from_dict_with_defaults(
        cls, data: Dict[str, Any], defaults: Dict[str, Any]
    ) -> "BaseModel":
        """
        从字典创建模型实例，使用默认值填充缺失字段
        """
        merged = {**defaults, **{k: v for k, v in data.items() if k in cls.get_fields()}}
        return cls(**merged)

    def to_dict(self) -> Dict[str, Any]:
        """将模型实例转为字典"""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
            else:
                result[key] = value
        return result

    def __repr__(self) -> str:
        fields = ", ".join(f"{k}={v!r}" for k, v in self.__dict__.items())
        return f"{self.__class__.__name__}({fields})"