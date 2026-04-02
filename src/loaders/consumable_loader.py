"""耗材数据加载器"""

from pathlib import Path
from typing import List, Type
from src.models.base import BaseModel
from src.models.consumable import Consumable
from src.loaders.base_loader import BaseLoader


class ConsumableLoader(BaseLoader):
    """耗材 CSV 加载器"""

    def get_file_path(self) -> Path:
        """返回耗材文件路径"""
        return self.data_dir / "consumables.csv"

    def get_model_class(self) -> Type[BaseModel]:
        """返回 Consumable 模型类"""
        return Consumable

    def parse_row(self, row: dict) -> dict:
        """
        解析耗材行数据

        CSV 字段: 耗材编号,耗材名称,对应设备型号,单位,采购价,供应商编号,安全库存
        模型字段: consumable_id, name, equipment_model, unit, unit_price,
                  supplier_id, safety_stock
        """
        return {
            "consumable_id": row.get("耗材编号", "").strip(),
            "name": row.get("耗材名称", "").strip(),
            "equipment_model": row.get("对应设备型号", "").strip(),
            "unit": row.get("单位", "").strip(),
            "unit_price": float(row.get("采购价", 0) or 0),
            "supplier_id": row.get("供应商编号", "").strip(),
            "safety_stock": int(row.get("安全库存", 0) or 0),
        }

    def load(self) -> List[Consumable]:
        """加载耗材列表"""
        return super().load()
