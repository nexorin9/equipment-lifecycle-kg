"""设备台账数据加载器"""

from pathlib import Path
from typing import List, Type
from src.models.base import BaseModel
from src.models.equipment import Equipment
from src.loaders.base_loader import BaseLoader


class EquipmentLoader(BaseLoader):
    """设备台账 CSV 加载器"""

    def get_file_path(self) -> Path:
        """返回设备台账文件路径"""
        return self.data_dir / "equipment_ledger.csv"

    def get_model_class(self) -> Type[BaseModel]:
        """返回 Equipment 模型类"""
        return Equipment

    def parse_row(self, row: dict) -> dict:
        """
        解析设备台账行数据

        CSV 字段: 设备编号,名称,型号,购置日期,维保到期日,责任人,科室,购置金额
        模型字段: equipment_id, name, model, purchase_date, warranty_expiry,
                  responsible_person, department, purchase_amount
        """
        return {
            "equipment_id": row.get("设备编号", "").strip(),
            "name": row.get("名称", "").strip(),
            "model": row.get("型号", "").strip(),
            "purchase_date": row.get("购置日期", "").strip(),
            "warranty_expiry": row.get("维保到期日", "").strip(),
            "responsible_person": row.get("责任人", "").strip(),
            "department": row.get("科室", "").strip(),
            "purchase_amount": float(row.get("购置金额", 0) or 0),
        }

    def load(self) -> List[Equipment]:
        """加载设备列表"""
        return super().load()
