"""维保记录数据加载器"""

from pathlib import Path
from typing import List, Type
from src.models.base import BaseModel
from src.models.maintenance import MaintenanceRecord
from src.loaders.base_loader import BaseLoader


class MaintenanceLoader(BaseLoader):
    """维保记录 CSV 加载器"""

    def get_file_path(self) -> Path:
        """返回维保记录文件路径"""
        return self.data_dir / "maintenance_records.csv"

    def get_model_class(self) -> Type[BaseModel]:
        """返回 MaintenanceRecord 模型类"""
        return MaintenanceRecord

    def parse_row(self, row: dict) -> dict:
        """
        解析维保记录行数据

        CSV 字段: 记录编号,设备编号,维修类型,维修日期,维修商,费用,备注
        模型字段: record_id, equipment_id, maintenance_type, maintenance_date,
                  vendor, cost, notes
        """
        return {
            "record_id": row.get("记录编号", "").strip(),
            "equipment_id": row.get("设备编号", "").strip(),
            "maintenance_type": row.get("维修类型", "").strip(),
            "maintenance_date": row.get("维修日期", "").strip(),
            "vendor": row.get("维修商", "").strip(),
            "cost": float(row.get("费用", 0) or 0),
            "notes": row.get("备注", "").strip(),
        }

    def load(self) -> List[MaintenanceRecord]:
        """加载维保记录列表"""
        return super().load()
