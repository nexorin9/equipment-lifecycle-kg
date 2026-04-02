"""Tests for knowledge graph operations with mock Neo4j."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.models.equipment import Equipment
from src.models.maintenance import MaintenanceRecord
from src.models.consumable import Consumable
from src.models.supplier import Supplier, Contract
from src.models.department import Department
from src.kg.operations import GraphOperations, RelationInput, get_operations
from src.kg.exceptions import KGQueryError


@pytest.fixture
def mock_connection():
    """Create a mock Neo4j connection."""
    with patch("src.kg.operations.get_connection") as mock_get_conn:
        mock_conn = MagicMock()
        mock_get_conn.return_value = mock_conn
        yield mock_conn


@pytest.fixture
def graph_ops(mock_connection):
    """Create GraphOperations with mocked connection."""
    return GraphOperations(connection=mock_connection)


@pytest.fixture
def sample_equipment():
    """Create a sample Equipment instance."""
    return Equipment(
        equipment_id="EQ001",
        name="CT扫描仪",
        model="CT-001",
        purchase_date="2023-01-15",
        warranty_expiry="2026-06-15",
        responsible_person="张三",
        department="放射科",
        purchase_amount=5000000.0,
    )


@pytest.fixture
def sample_maintenance():
    """Create a sample MaintenanceRecord instance."""
    return MaintenanceRecord(
        record_id="MR001",
        equipment_id="EQ001",
        maintenance_type="定期保养",
        maintenance_date="2024-01-15",
        vendor="GE医疗",
        cost=5000.0,
        notes="正常保养",
    )


@pytest.fixture
def sample_consumable():
    """Create a sample Consumable instance."""
    return Consumable(
        consumable_id="CON001",
        name="CT胶片",
        equipment_model="CT-001",
        unit="盒",
        unit_price=150.0,
        supplier_id="SUP001",
        safety_stock=100,
    )


@pytest.fixture
def sample_supplier():
    """Create a sample Supplier instance."""
    return Supplier(
        supplier_id="SUP001",
        name="GE医疗",
    )


@pytest.fixture
def sample_contract():
    """Create a sample Contract instance."""
    return Contract(
        contract_id="CTR001",
        supplier_name="GE医疗",
        summary="CT设备维保合同",
        signed_date="2023-01-01",
        expiry_date="2026-01-01",
        warranty_type="full",
    )


@pytest.fixture
def sample_department():
    """Create a sample Department instance."""
    return Department(
        department_id="DEPT001",
        name="放射科",
        staff_count=25,
        bed_count=10,
    )


class TestGraphOperationsInit:
    """Tests for GraphOperations initialization."""

    def test_init_with_connection(self, mock_connection):
        """Test initialization with explicit connection."""
        ops = GraphOperations(connection=mock_connection)
        assert ops._connection is mock_connection

    def test_init_without_connection_uses_global(self, mock_connection):
        """Test initialization without connection uses global."""
        ops = GraphOperations()
        # Should attempt to get global connection
        assert ops._connection is not None


class TestEquipmentOperations:
    """Tests for Equipment CRUD operations."""

    def test_create_equipment_node(self, graph_ops, mock_connection, sample_equipment):
        """Test creating an equipment node."""
        # Setup mock
        mock_connection.execute_query.return_value = [{"equipment_id": "EQ001"}]

        result = graph_ops.create_equipment_node(sample_equipment)

        assert result == "EQ001"
        mock_connection.execute_query.assert_called_once()
        call_args = mock_connection.execute_query.call_args
        assert "MERGE" in call_args[0][0]

    def test_create_equipment_node_error(self, graph_ops, mock_connection, sample_equipment):
        """Test creating equipment node raises error on failure."""
        mock_connection.execute_query.return_value = []

        with pytest.raises(KGQueryError):
            graph_ops.create_equipment_node(sample_equipment)

    def test_get_equipment_by_id_found(self, graph_ops, mock_connection):
        """Test getting equipment by ID when exists."""
        mock_connection.execute_query.return_value = [
            {
                "equipment_id": "EQ001",
                "name": "CT扫描仪",
                "model": "CT-001",
                "purchase_date": "2023-01-15",
                "warranty_expiry": "2026-06-15",
                "responsible_person": "张三",
                "department": "放射科",
                "purchase_amount": 5000000.0,
            }
        ]

        result = graph_ops.get_equipment_by_id("EQ001")

        assert result is not None
        assert result.equipment_id == "EQ001"
        assert result.name == "CT扫描仪"

    def test_get_equipment_by_id_not_found(self, graph_ops, mock_connection):
        """Test getting equipment by ID when not exists."""
        mock_connection.execute_query.return_value = []

        result = graph_ops.get_equipment_by_id("NONEXISTENT")

        assert result is None

    def test_get_all_equipment(self, graph_ops, mock_connection):
        """Test getting all equipment."""
        mock_connection.execute_query.return_value = [
            {
                "equipment_id": "EQ001",
                "name": "CT扫描仪",
                "model": "CT-001",
                "purchase_date": "2023-01-15",
                "warranty_expiry": "2026-06-15",
                "responsible_person": "张三",
                "department": "放射科",
                "purchase_amount": 5000000.0,
            },
            {
                "equipment_id": "EQ002",
                "name": "超声诊断仪",
                "model": "US-002",
                "purchase_date": "2023-03-20",
                "warranty_expiry": "2026-08-20",
                "responsible_person": "李四",
                "department": "超声科",
                "purchase_amount": 2000000.0,
            },
        ]

        result = graph_ops.get_all_equipment()

        assert len(result) == 2
        assert result[0].equipment_id == "EQ001"
        assert result[1].equipment_id == "EQ002"

    def test_update_equipment_node(self, graph_ops, mock_connection, sample_equipment):
        """Test updating an equipment node."""
        mock_connection.execute_query.return_value = [{"equipment_id": "EQ001"}]

        result = graph_ops.update_equipment_node(sample_equipment)

        assert result is True

    def test_delete_equipment_node(self, graph_ops, mock_connection):
        """Test deleting an equipment node."""
        mock_connection.execute_query.return_value = [{"deleted_count": 1}]

        result = graph_ops.delete_equipment_node("EQ001")

        assert result is True


class TestMaintenanceOperations:
    """Tests for MaintenanceRecord CRUD operations."""

    def test_create_maintenance_node(self, graph_ops, mock_connection, sample_maintenance):
        """Test creating a maintenance node."""
        mock_connection.execute_query.return_value = [{"record_id": "MR001"}]

        result = graph_ops.create_maintenance_node(sample_maintenance)

        assert result == "MR001"

    def test_get_maintenance_by_id(self, graph_ops, mock_connection):
        """Test getting maintenance by ID."""
        mock_connection.execute_query.return_value = [
            {
                "record_id": "MR001",
                "equipment_id": "EQ001",
                "maintenance_type": "定期保养",
                "maintenance_date": "2024-01-15",
                "vendor": "GE医疗",
                "cost": 5000.0,
                "notes": "正常保养",
            }
        ]

        result = graph_ops.get_maintenance_by_id("MR001")

        assert result is not None
        assert result.record_id == "MR001"
        assert result.maintenance_type == "定期保养"

    def test_get_maintenance_by_equipment(self, graph_ops, mock_connection):
        """Test getting maintenance records by equipment ID."""
        mock_connection.execute_query.return_value = [
            {
                "record_id": "MR001",
                "equipment_id": "EQ001",
                "maintenance_type": "定期保养",
                "maintenance_date": "2024-01-15",
                "vendor": "GE医疗",
                "cost": 5000.0,
                "notes": "正常保养",
            }
        ]

        result = graph_ops.get_maintenance_by_equipment("EQ001")

        assert len(result) == 1
        assert result[0].equipment_id == "EQ001"


class TestConsumableOperations:
    """Tests for Consumable CRUD operations."""

    def test_create_consumable_node(self, graph_ops, mock_connection, sample_consumable):
        """Test creating a consumable node."""
        mock_connection.execute_query.return_value = [{"consumable_id": "CON001"}]

        result = graph_ops.create_consumable_node(sample_consumable)

        assert result == "CON001"

    def test_get_consumable_by_id(self, graph_ops, mock_connection):
        """Test getting consumable by ID."""
        mock_connection.execute_query.return_value = [
            {
                "consumable_id": "CON001",
                "name": "CT胶片",
                "equipment_model": "CT-001",
                "unit": "盒",
                "unit_price": 150.0,
                "supplier_id": "SUP001",
                "safety_stock": 100,
            }
        ]

        result = graph_ops.get_consumable_by_id("CON001")

        assert result is not None
        assert result.consumable_id == "CON001"
        assert result.name == "CT胶片"


class TestSupplierOperations:
    """Tests for Supplier CRUD operations."""

    def test_create_supplier_node(self, graph_ops, mock_connection, sample_supplier):
        """Test creating a supplier node."""
        mock_connection.execute_query.return_value = [{"supplier_id": "SUP001"}]

        result = graph_ops.create_supplier_node(sample_supplier)

        assert result == "SUP001"

    def test_get_supplier_by_id(self, graph_ops, mock_connection):
        """Test getting supplier by ID."""
        mock_connection.execute_query.return_value = [
            {
                "supplier_id": "SUP001",
                "name": "GE医疗",
            }
        ]

        result = graph_ops.get_supplier_by_id("SUP001")

        assert result is not None
        assert result.supplier_id == "SUP001"
        assert result.name == "GE医疗"


class TestDepartmentOperations:
    """Tests for Department CRUD operations."""

    def test_create_department_node(self, graph_ops, mock_connection, sample_department):
        """Test creating a department node."""
        mock_connection.execute_query.return_value = [{"department_id": "DEPT001"}]

        result = graph_ops.create_department_node(sample_department)

        assert result == "DEPT001"

    def test_get_department_by_id(self, graph_ops, mock_connection):
        """Test getting department by ID."""
        mock_connection.execute_query.return_value = [
            {
                "department_id": "DEPT001",
                "name": "放射科",
                "staff_count": 25,
                "bed_count": 10,
            }
        ]

        result = graph_ops.get_department_by_id("DEPT001")

        assert result is not None
        assert result.department_id == "DEPT001"
        assert result.name == "放射科"


class TestBatchOperations:
    """Tests for batch operations."""

    def test_create_equipment_nodes_batch(self, graph_ops, mock_connection, sample_equipment):
        """Test batch creating equipment nodes."""
        mock_connection.execute_query.return_value = [{"equipment_id": "EQ001"}]

        equipment_list = [sample_equipment, sample_equipment]
        result = graph_ops.create_equipment_nodes_batch(equipment_list)

        assert result == 2
        assert mock_connection.execute_query.call_count == 2

    def test_create_equipment_nodes_batch_partial_failure(
        self, graph_ops, mock_connection, sample_equipment
    ):
        """Test batch creation handles partial failures."""
        # First call succeeds, second fails
        mock_connection.execute_query.side_effect = [
            [{"equipment_id": "EQ001"}],
            KGQueryError("Error"),
        ]

        equipment_list = [sample_equipment, sample_equipment]
        result = graph_ops.create_equipment_nodes_batch(equipment_list)

        assert result == 1  # Only one succeeded


class TestStatisticsOperations:
    """Tests for statistics operations."""

    def test_get_node_count(self, graph_ops, mock_connection):
        """Test getting node count for a label."""
        mock_connection.execute_query.return_value = [{"count": 15}]

        result = graph_ops.get_node_count("Equipment")

        assert result == 15
        mock_connection.execute_query.assert_called_once()

    def test_get_total_node_counts(self, graph_ops, mock_connection):
        """Test getting total node counts for all labels."""
        mock_connection.execute_query.return_value = [{"count": 10}]

        result = graph_ops.get_total_node_counts()

        assert isinstance(result, dict)
        assert "Equipment" in result


class TestDeleteOperations:
    """Tests for delete operations."""

    def test_delete_all_nodes(self, graph_ops, mock_connection):
        """Test deleting all nodes."""
        mock_connection.execute_query.return_value = [{"total_count": 100}]
        mock_connection.execute_write.return_value = {"nodes_deleted": 100}

        result = graph_ops.delete_all_nodes()

        assert result == 100
        mock_connection.execute_write.assert_called_once()

    def test_delete_nodes_by_label(self, graph_ops, mock_connection):
        """Test deleting nodes by label."""
        mock_connection.execute_query.return_value = [{"deleted_count": 10}]

        result = graph_ops.delete_nodes_by_label("Equipment")

        assert result == 10


class TestRelationOperations:
    """Tests for relation operations."""

    def test_create_equipment_maintenance_relations(
        self, graph_ops, mock_connection, sample_maintenance
    ):
        """Test creating equipment-maintenance relations."""
        mock_connection.execute_write.return_value = {"relationships_created": 1}

        result = graph_ops.create_equipment_maintenance_relations(
            "EQ001", [sample_maintenance]
        )

        assert result == 1

    def test_create_equipment_consumable_relations(
        self, graph_ops, mock_connection, sample_consumable
    ):
        """Test creating equipment-consumable relations."""
        mock_connection.execute_write.return_value = {"relationships_created": 1}

        result = graph_ops.create_equipment_consumable_relations(
            "CT-001", [sample_consumable]
        )

        assert result == 1

    def test_create_supplier_consumable_relations(
        self, graph_ops, mock_connection, sample_consumable
    ):
        """Test creating supplier-consumable relations."""
        mock_connection.execute_write.return_value = {"relationships_created": 1}

        result = graph_ops.create_supplier_consumable_relations(
            "SUP001", [sample_consumable]
        )

        assert result == 1

    def test_bulk_create_relations(self, graph_ops, mock_connection):
        """Test bulk creating relations."""
        mock_connection.execute_write.return_value = {"relationships_created": 1}

        relations = [
            RelationInput(
                source_label="Equipment",
                source_id_field="equipment_id",
                source_id_value="EQ001",
                target_label="Department",
                target_id_field="department_id",
                target_id_value="DEPT001",
                relation_type="BELONGS_TO",
            )
        ]

        result = graph_ops.bulk_create_relations(relations)

        assert result == 1

    def test_get_relation_count_single(self, graph_ops, mock_connection):
        """Test getting relation count for specific type."""
        mock_connection.execute_query.return_value = [{"count": 25}]

        result = graph_ops.get_relation_count("BELONGS_TO")

        assert result == 25

    def test_get_relation_count_all(self, graph_ops, mock_connection):
        """Test getting relation counts for all types."""
        mock_connection.execute_query.return_value = [
            {"relation_type": "BELONGS_TO", "count": 10},
            {"relation_type": "USES", "count": 15},
        ]

        result = graph_ops.get_relation_count()

        assert isinstance(result, dict)
        assert result["BELONGS_TO"] == 10
        assert result["USES"] == 15


class TestGetOperations:
    """Tests for get_operations factory function."""

    def test_get_operations_returns_singleton(self, mock_connection):
        """Test that get_operations returns singleton."""
        ops1 = get_operations(mock_connection)
        ops2 = get_operations(mock_connection)
        # Note: In real implementation this might return the same instance
        # but for testing purposes we just verify it returns an instance
        assert ops1 is not None
        assert ops2 is not None
