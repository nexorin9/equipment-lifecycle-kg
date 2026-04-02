"""pytest fixtures and mock utilities for testing."""

import sys
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

# Add src to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture
def sample_equipment_data():
    """Sample equipment data for testing."""
    return {
        "equipment_id": "EQ001",
        "name": "CT扫描仪",
        "model": "CT-001",
        "purchase_date": "2023-01-15",
        "warranty_expiry": (datetime.now() + timedelta(days=180)).strftime("%Y-%m-%d"),
        "responsible_person": "张三",
        "department": "放射科",
        "purchase_amount": 5000000.0,
    }


@pytest.fixture
def sample_maintenance_record_data():
    """Sample maintenance record data for testing."""
    return {
        "record_id": "MR001",
        "equipment_id": "EQ001",
        "maintenance_type": "定期保养",
        "maintenance_date": "2024-01-15",
        "vendor": "GE医疗",
        "cost": 5000.0,
        "notes": "正常保养",
    }


@pytest.fixture
def sample_consumable_data():
    """Sample consumable data for testing."""
    return {
        "consumable_id": "CON001",
        "name": "CT胶片",
        "equipment_model": "CT-001",
        "unit": "盒",
        "unit_price": 150.0,
        "supplier_id": "SUP001",
        "safety_stock": 100,
    }


@pytest.fixture
def sample_supplier_data():
    """Sample supplier data for testing."""
    return {
        "supplier_id": "SUP001",
        "name": "GE医疗",
    }


@pytest.fixture
def sample_department_data():
    """Sample department data for testing."""
    return {
        "department_id": "DEPT001",
        "name": "放射科",
        "staff_count": 25,
        "bed_count": 10,
    }


@pytest.fixture
def mock_neo4j_driver():
    """Mock Neo4j driver for testing without database."""
    driver = MagicMock()
    session = MagicMock()
    transaction = MagicMock()
    result = MagicMock()

    # Configure mock chain
    driver.session.return_value = session
    session.begin_transaction.return_value = transaction
    transaction.run.return_value = result
    result.__iter__ = lambda self: iter([])

    return driver


@pytest.fixture
def mock_neo4j_connection(mock_neo4j_driver):
    """Mock Neo4j connection for testing."""
    with patch("src.kg.connection.Neo4jConnection") as mock_conn_class:
        mock_conn = MagicMock()
        mock_conn.driver = mock_neo4j_driver
        mock_conn_class.return_value = mock_conn
        yield mock_conn


@pytest.fixture
def data_dir():
    """Return the data directory path."""
    return str(Path(__file__).parent.parent / "data")


@pytest.fixture
def csv_temp_dir(tmp_path):
    """Create a temporary directory with sample CSV files for testing loaders."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    # Create equipment CSV
    equipment_csv = data_dir / "equipment_ledger.csv"
    equipment_csv.write_text(
        "设备编号,名称,型号,购置日期,维保到期日,责任人,科室,购置金额\n"
        "EQ001,CT扫描仪,CT-001,2023-01-15,2026-06-15,张三,放射科,5000000\n"
        "EQ002,超声诊断仪,US-002,2023-03-20,2026-08-20,李四,超声科,2000000\n",
        encoding="utf-8-sig",
    )

    # Create maintenance CSV
    maintenance_csv = data_dir / "maintenance_records.csv"
    maintenance_csv.write_text(
        "记录编号,设备编号,维修类型,维修日期,维修商,费用,备注\n"
        "MR001,EQ001,定期保养,2024-01-15,GE医疗,5000,正常保养\n"
        "MR002,EQ002,故障维修,2024-02-20,西门子,8000,探头更换\n",
        encoding="utf-8-sig",
    )

    # Create consumables CSV
    consumables_csv = data_dir / "consumables.csv"
    consumables_csv.write_text(
        "耗材编号,耗材名称,对应设备型号,单位,采购价,供应商编号,安全库存\n"
        "CON001,CT胶片,CT-001,盒,150,SUP001,100\n"
        "CON002,超声探头,US-002,个,5000,SUP002,10\n",
        encoding="utf-8-sig",
    )

    # Create departments CSV
    departments_csv = data_dir / "departments.csv"
    departments_csv.write_text(
        "科室编号,科室名称,人数,床位数\n"
        "DEPT001,放射科,25,10\n"
        "DEPT002,超声科,15,5\n",
        encoding="utf-8-sig",
    )

    # Create supplier_contracts CSV
    supplier_csv = data_dir / "supplier_contracts.csv"
    supplier_csv.write_text(
        "合同编号,供应商名称,合同内容摘要,签订日期,到期日期,维保类型\n"
        "CTR001,GE医疗,CT设备维保合同,2023-01-01,2026-01-01,full\n",
        encoding="utf-8-sig",
    )

    return str(data_dir)
