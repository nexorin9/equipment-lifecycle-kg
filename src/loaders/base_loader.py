"""数据加载器基类"""

import csv
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Type, TypeVar, Dict, Any

T = TypeVar("T")

from src.models.base import BaseModel


class BaseLoader(ABC):
    """数据加载器基类，定义统一的加载接口"""

    def __init__(self, data_dir: str = "data"):
        """
        初始化加载器

        Args:
            data_dir: 数据目录路径
        """
        self.data_dir = Path(data_dir)

    @abstractmethod
    def get_file_path(self) -> Path:
        """返回数据文件路径"""
        pass

    @abstractmethod
    def get_model_class(self) -> Type[BaseModel]:
        """返回对应的数据模型类"""
        pass

    @abstractmethod
    def parse_row(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """解析行数据，处理类型转换和字段映射"""
        pass

    def load(self) -> List[BaseModel]:
        """
        加载数据文件，返回模型实例列表

        Returns:
            模型实例列表

        Raises:
            FileNotFoundError: 数据文件不存在
            ValueError: 数据格式错误
        """
        file_path = self.get_file_path()

        if not file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")

        results: List[BaseModel] = []
        model_class = self.get_model_class()

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)

            for row_num, row in enumerate(reader, start=2):
                try:
                    parsed = self.parse_row(row)
                    instance = model_class.from_dict(parsed)
                    results.append(instance)
                except Exception as e:
                    raise ValueError(
                        f"第 {row_num} 行数据解析错误: {e}, 数据: {row}"
                    ) from e

        return results

    def load_as_dicts(self) -> List[Dict[str, Any]]:
        """
        加载数据文件，返回字典列表（不转换为模型）

        Returns:
            字典列表
        """
        file_path = self.get_file_path()

        if not file_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {file_path}")

        results: List[Dict[str, Any]] = []

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                results.append(self.parse_row(dict(row)))

        return results

    def count(self) -> int:
        """返回数据行数"""
        file_path = self.get_file_path()

        if not file_path.exists():
            return 0

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            next(reader, None)
            return sum(1 for _ in reader)
