"""供应商和合同数据加载器"""

from pathlib import Path
from typing import List, Type, Dict, Set
from src.models.base import BaseModel
from src.models.supplier import Supplier, Contract
from src.models.department import Department
from src.loaders.base_loader import BaseLoader


class ContractLoader(BaseLoader):
    """供应商合同 CSV 加载器"""

    def get_file_path(self) -> Path:
        """返回供应商合同文件路径"""
        return self.data_dir / "supplier_contracts.csv"

    def get_model_class(self) -> Type[BaseModel]:
        """返回 Contract 模型类"""
        return Contract

    def parse_row(self, row: dict) -> dict:
        """
        解析合同行数据

        CSV 字段: 合同编号,供应商名称,合同内容摘要,签订日期,到期日期,维保类型
        模型字段: contract_id, supplier_name, summary, signed_date, expiry_date, warranty_type
        """
        return {
            "contract_id": row.get("合同编号", "").strip(),
            "supplier_name": row.get("供应商名称", "").strip(),
            "summary": row.get("合同内容摘要", "").strip(),
            "signed_date": row.get("签订日期", "").strip(),
            "expiry_date": row.get("到期日期", "").strip(),
            "warranty_type": row.get("维保类型", "").strip() or "全保",
        }

    def load(self) -> List[Contract]:
        """加载合同列表"""
        return super().load()

    def load_suppliers(self) -> List[Supplier]:
        """
        从合同数据中提取唯一供应商列表

        根据供应商名称去重，生成供应商 ID
        """
        contracts = self.load()
        seen_names: Set[str] = set()
        suppliers: List[Supplier] = []

        for contract in contracts:
            if contract.supplier_name not in seen_names:
                seen_names.add(contract.supplier_name)
                supplier_id = f"SUP{len(suppliers) + 1:03d}"
                suppliers.append(
                    Supplier(supplier_id=supplier_id, name=contract.supplier_name)
                )

        return suppliers


class SupplierLoader(BaseLoader):
    """供应商数据加载器（从耗材 CSV 提取唯一供应商）"""

    def __init__(self, data_dir: str = "data"):
        super().__init__(data_dir)
        self._suppliers_cache: List[Supplier] | None = None

    def get_file_path(self) -> Path:
        """返回耗材文件路径（从中提取供应商信息）"""
        return self.data_dir / "consumables.csv"

    def get_model_class(self) -> Type[BaseModel]:
        """返回 Supplier 模型类"""
        return Supplier

    def parse_row(self, row: dict) -> dict:
        """此方法不被 load() 使用，使用 load_suppliers() 代替"""
        return {
            "supplier_id": row.get("供应商编号", "").strip(),
            "name": "",
        }

    def load_suppliers(self) -> List[Supplier]:
        """
        从耗材数据中提取唯一供应商列表

        Returns:
            唯一供应商列表
        """
        if self._suppliers_cache is not None:
            return self._suppliers_cache

        file_path = self.get_file_path()
        seen: Dict[str, str] = {}
        suppliers: List[Supplier] = []

        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                supplier_id = row.get("供应商编号", "").strip()
                name = row.get("耗材名称", "").strip().split(" ")[0]

                if supplier_id and supplier_id not in seen:
                    seen[supplier_id] = name
                    suppliers.append(Supplier(supplier_id=supplier_id, name=name))

        suppliers.sort(key=lambda s: s.supplier_id)
        self._suppliers_cache = suppliers
        return suppliers

    def load(self) -> List[Supplier]:
        """加载供应商列表"""
        return self.load_suppliers()


import csv


class DepartmentLoader(BaseLoader):
    """科室数据加载器"""

    def get_file_path(self) -> Path:
        """返回科室文件路径"""
        return self.data_dir / "departments.csv"

    def get_model_class(self) -> Type[BaseModel]:
        """返回 Department 模型类"""
        return Department

    def parse_row(self, row: dict) -> dict:
        """
        解析科室行数据

        CSV 字段: 科室编号,科室名称,人数,床位数
        模型字段: department_id, name, staff_count, bed_count
        """
        return {
            "department_id": row.get("科室编号", "").strip(),
            "name": row.get("科室名称", "").strip(),
            "staff_count": int(row.get("人数", 0) or 0),
            "bed_count": int(row.get("床位数", 0) or 0),
        }

    def load(self) -> List[Department]:
        """加载科室列表"""
        return super().load()
