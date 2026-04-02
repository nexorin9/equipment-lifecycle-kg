"""Tests for data loaders."""

import sys
from pathlib import Path

import pytest

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.loaders.equipment_loader import EquipmentLoader
from src.loaders.maintenance_loader import MaintenanceLoader
from src.loaders.consumable_loader import ConsumableLoader
from src.loaders.supplier_loader import ContractLoader, SupplierLoader, DepartmentLoader
from src.loaders.loader_factory import LoaderFactory


class TestEquipmentLoader:
    """Tests for EquipmentLoader."""

    def test_load_from_csv(self, csv_temp_dir):
        """Test loading equipment data from CSV."""
        loader = EquipmentLoader(data_dir=csv_temp_dir)
        equipment_list = loader.load()
        assert len(equipment_list) == 2
        assert equipment_list[0].equipment_id == "EQ001"
        assert equipment_list[0].name == "CT扫描仪"
        assert equipment_list[1].equipment_id == "EQ002"

    def test_parse_row(self, csv_temp_dir):
        """Test row parsing converts Chinese headers to English fields."""
        loader = EquipmentLoader(data_dir=csv_temp_dir)
        row = {
            "设备编号": "EQ999",
            "名称": "测试设备",
            "型号": "TEST-001",
            "购置日期": "2024-01-01",
            "维保到期日": "2027-01-01",
            "责任人": "测试员",
            "科室": "测试科",
            "购置金额": "100000",
        }
        parsed = loader.parse_row(row)
        assert parsed["equipment_id"] == "EQ999"
        assert parsed["name"] == "测试设备"
        assert parsed["purchase_amount"] == 100000.0

    def test_load_as_dicts(self, csv_temp_dir):
        """Test loading data as dictionaries."""
        loader = EquipmentLoader(data_dir=csv_temp_dir)
        dicts = loader.load_as_dicts()
        assert len(dicts) == 2
        assert dicts[0]["equipment_id"] == "EQ001"

    def test_count(self, csv_temp_dir):
        """Test counting records."""
        loader = EquipmentLoader(data_dir=csv_temp_dir)
        assert loader.count() == 2

    def test_file_not_found(self, tmp_path):
        """Test FileNotFoundError when CSV doesn't exist."""
        loader = EquipmentLoader(data_dir=str(tmp_path))
        with pytest.raises(FileNotFoundError):
            loader.load()


class TestMaintenanceLoader:
    """Tests for MaintenanceLoader."""

    def test_load_from_csv(self, csv_temp_dir):
        """Test loading maintenance records from CSV."""
        loader = MaintenanceLoader(data_dir=csv_temp_dir)
        records = loader.load()
        assert len(records) == 2
        assert records[0].record_id == "MR001"
        assert records[0].maintenance_type == "定期保养"
        assert records[1].record_id == "MR002"

    def test_parse_row(self, csv_temp_dir):
        """Test row parsing for maintenance records."""
        loader = MaintenanceLoader(data_dir=csv_temp_dir)
        row = {
            "记录编号": "MR999",
            "设备编号": "EQ999",
            "维修类型": "故障维修",
            "维修日期": "2024-03-01",
            "维修商": "测试商",
            "费用": "9999",
            "备注": "测试备注",
        }
        parsed = loader.parse_row(row)
        assert parsed["record_id"] == "MR999"
        assert parsed["equipment_id"] == "EQ999"
        assert parsed["maintenance_type"] == "故障维修"
        assert parsed["cost"] == 9999.0

    def test_count(self, csv_temp_dir):
        """Test counting maintenance records."""
        loader = MaintenanceLoader(data_dir=csv_temp_dir)
        assert loader.count() == 2


class TestConsumableLoader:
    """Tests for ConsumableLoader."""

    def test_load_from_csv(self, csv_temp_dir):
        """Test loading consumables from CSV."""
        loader = ConsumableLoader(data_dir=csv_temp_dir)
        consumables = loader.load()
        assert len(consumables) == 2
        assert consumables[0].consumable_id == "CON001"
        assert consumables[0].name == "CT胶片"

    def test_parse_row(self, csv_temp_dir):
        """Test row parsing for consumables."""
        loader = ConsumableLoader(data_dir=csv_temp_dir)
        row = {
            "耗材编号": "CON999",
            "耗材名称": "测试耗材",
            "对应设备型号": "TEST-001",
            "单位": "个",
            "采购价": "99.99",
            "供应商编号": "SUP999",
            "安全库存": "50",
        }
        parsed = loader.parse_row(row)
        assert parsed["consumable_id"] == "CON999"
        assert parsed["name"] == "测试耗材"
        assert parsed["unit_price"] == 99.99
        assert parsed["safety_stock"] == 50


class TestDepartmentLoader:
    """Tests for DepartmentLoader."""

    def test_load_from_csv(self, csv_temp_dir):
        """Test loading departments from CSV."""
        loader = DepartmentLoader(data_dir=csv_temp_dir)
        departments = loader.load()
        assert len(departments) == 2
        assert departments[0].department_id == "DEPT001"
        assert departments[0].name == "放射科"

    def test_parse_row(self, csv_temp_dir):
        """Test row parsing for departments."""
        loader = DepartmentLoader(data_dir=csv_temp_dir)
        row = {
            "科室编号": "DEPT999",
            "科室名称": "测试科室",
            "人数": "30",
            "床位数": "15",
        }
        parsed = loader.parse_row(row)
        assert parsed["department_id"] == "DEPT999"
        assert parsed["name"] == "测试科室"
        assert parsed["staff_count"] == 30
        assert parsed["bed_count"] == 15


class TestLoaderFactory:
    """Tests for LoaderFactory."""

    def test_create_equipment_loader(self, csv_temp_dir):
        """Test creating equipment loader."""
        loader = LoaderFactory.create_equipment_loader(data_dir=csv_temp_dir)
        assert isinstance(loader, EquipmentLoader)

    def test_create_maintenance_loader(self, csv_temp_dir):
        """Test creating maintenance loader."""
        loader = LoaderFactory.create_maintenance_loader(data_dir=csv_temp_dir)
        assert isinstance(loader, MaintenanceLoader)

    def test_create_consumable_loader(self, csv_temp_dir):
        """Test creating consumable loader."""
        loader = LoaderFactory.create_consumable_loader(data_dir=csv_temp_dir)
        assert isinstance(loader, ConsumableLoader)

    def test_create_contract_loader(self, csv_temp_dir):
        """Test creating contract loader."""
        loader = LoaderFactory.create_contract_loader(data_dir=csv_temp_dir)
        assert isinstance(loader, ContractLoader)

    def test_create_supplier_loader(self, csv_temp_dir):
        """Test creating supplier loader."""
        loader = LoaderFactory.create_supplier_loader(data_dir=csv_temp_dir)
        assert isinstance(loader, SupplierLoader)

    def test_create_department_loader(self, csv_temp_dir):
        """Test creating department loader."""
        loader = LoaderFactory.create_department_loader(data_dir=csv_temp_dir)
        assert isinstance(loader, DepartmentLoader)

    def test_load_all(self, csv_temp_dir):
        """Test loading all data types."""
        data = LoaderFactory.load_all(data_dir=csv_temp_dir)
        assert "equipment" in data
        assert "maintenance" in data
        assert "consumables" in data
        assert "departments" in data
        assert len(data["equipment"]) == 2
        assert len(data["maintenance"]) == 2
        assert len(data["consumables"]) == 2
        assert len(data["departments"]) == 2
