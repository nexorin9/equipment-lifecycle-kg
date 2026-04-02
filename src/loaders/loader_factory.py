"""数据加载器工厂"""

from src.loaders.equipment_loader import EquipmentLoader
from src.loaders.maintenance_loader import MaintenanceLoader
from src.loaders.consumable_loader import ConsumableLoader
from src.loaders.supplier_loader import ContractLoader, SupplierLoader, DepartmentLoader


class LoaderFactory:
    """数据加载器工厂，根据文件类型返回对应加载器"""

    FILE_TYPE_MAP = {
        "equipment_ledger.csv": EquipmentLoader,
        "maintenance_records.csv": MaintenanceLoader,
        "consumables.csv": ConsumableLoader,
        "supplier_contracts.csv": ContractLoader,
        "departments.csv": DepartmentLoader,
    }

    @classmethod
    def create_loader(
        cls, file_name: str, data_dir: str = "data"
    ) -> EquipmentLoader | MaintenanceLoader | ConsumableLoader | ContractLoader | DepartmentLoader | SupplierLoader:
        """
        根据文件名创建对应的加载器

        Args:
            file_name: CSV 文件名
            data_dir: 数据目录

        Returns:
            对应的加载器实例

        Raises:
            ValueError: 不支持的文件类型
        """
        if file_name not in cls.FILE_TYPE_MAP:
            supported = ", ".join(cls.FILE_TYPE_MAP.keys())
            raise ValueError(
                f"不支持的文件类型: {file_name}。支持的类型: {supported}"
            )

        loader_class = cls.FILE_TYPE_MAP[file_name]
        return loader_class(data_dir=data_dir)

    @classmethod
    def create_equipment_loader(cls, data_dir: str = "data") -> EquipmentLoader:
        """创建设备加载器"""
        return EquipmentLoader(data_dir=data_dir)

    @classmethod
    def create_maintenance_loader(cls, data_dir: str = "data") -> MaintenanceLoader:
        """创建维保记录加载器"""
        return MaintenanceLoader(data_dir=data_dir)

    @classmethod
    def create_consumable_loader(cls, data_dir: str = "data") -> ConsumableLoader:
        """创建耗材加载器"""
        return ConsumableLoader(data_dir=data_dir)

    @classmethod
    def create_contract_loader(cls, data_dir: str = "data") -> ContractLoader:
        """创建合同加载器"""
        return ContractLoader(data_dir=data_dir)

    @classmethod
    def create_supplier_loader(cls, data_dir: str = "data") -> SupplierLoader:
        """创建供应商加载器"""
        return SupplierLoader(data_dir=data_dir)

    @classmethod
    def create_department_loader(cls, data_dir: str = "data") -> DepartmentLoader:
        """创建科室加载器"""
        return DepartmentLoader(data_dir=data_dir)

    @classmethod
    def load_all(cls, data_dir: str = "data") -> dict:
        """
        加载所有数据

        Returns:
            包含所有数据的字典:
            {
                "equipment": List[Equipment],
                "maintenance": List[MaintenanceRecord],
                "consumables": List[Consumable],
                "contracts": List[Contract],
                "suppliers": List[Supplier],
                "departments": List[Department],
            }
        """
        return {
            "equipment": cls.create_equipment_loader(data_dir).load(),
            "maintenance": cls.create_maintenance_loader(data_dir).load(),
            "consumables": cls.create_consumable_loader(data_dir).load(),
            "contracts": cls.create_contract_loader(data_dir).load(),
            "suppliers": cls.create_supplier_loader(data_dir).load(),
            "departments": cls.create_department_loader(data_dir).load(),
        }
