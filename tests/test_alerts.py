"""Tests for maintenance alerts module."""

import sys
from pathlib import Path
from datetime import datetime, timedelta


# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.alerts.maintenance_alert import (
    MaintenanceAlert,
    AlertRecord,
    AlertPriority,
    format_alert_message,
    format_brief_alert,
    get_alerts,
    get_overdue_alerts,
)


class TestAlertPriority:
    """Tests for AlertPriority enum."""

    def test_priority_values(self):
        """Test AlertPriority enum values."""
        assert AlertPriority.CRITICAL.value == "高"
        assert AlertPriority.WARNING.value == "中"
        assert AlertPriority.NOTICE.value == "低"


class TestAlertRecord:
    """Tests for AlertRecord dataclass."""

    def test_alert_record_creation(self):
        """Test creating an AlertRecord instance."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-12-31",
            days_remaining=90,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        assert alert.equipment_id == "EQ001"
        assert alert.equipment_name == "CT扫描仪"
        assert alert.days_remaining == 90
        assert alert.is_overdue is False

    def test_alert_record_priority_critical_overdue(self):
        """Test CRITICAL priority for overdue equipment."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-01-01",
            days_remaining=-10,  # Overdue
            is_overdue=True,
            responsible_person="张三",
            department="放射科",
        )
        assert alert.priority == AlertPriority.CRITICAL

    def test_alert_record_priority_critical_7days(self):
        """Test CRITICAL priority when <= 7 days remaining."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry=(datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d"),
            days_remaining=5,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        assert alert.priority == AlertPriority.CRITICAL

    def test_alert_record_priority_warning(self):
        """Test WARNING priority when 8-30 days remaining."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry=(datetime.now() + timedelta(days=20)).strftime("%Y-%m-%d"),
            days_remaining=20,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        assert alert.priority == AlertPriority.WARNING

    def test_alert_record_priority_notice(self):
        """Test NOTICE priority when > 30 days remaining."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry=(datetime.now() + timedelta(days=60)).strftime("%Y-%m-%d"),
            days_remaining=60,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        assert alert.priority == AlertPriority.NOTICE


class TestMaintenanceAlert:
    """Tests for MaintenanceAlert class."""

    def test_initialization_csv_mode(self, csv_temp_dir):
        """Test initialization in CSV mode."""
        alert = MaintenanceAlert(use_neo4j=False, data_dir=csv_temp_dir)
        assert alert.use_neo4j is False
        assert alert.data_dir == csv_temp_dir

    def test_initialization_neo4j_mode(self, csv_temp_dir):
        """Test initialization in Neo4j mode."""
        alert = MaintenanceAlert(use_neo4j=True, data_dir=csv_temp_dir)
        assert alert.use_neo4j is True

    def test_get_due_alerts_csv_mode(self, csv_temp_dir):
        """Test getting due alerts in CSV mode."""
        alert = MaintenanceAlert(use_neo4j=False, data_dir=csv_temp_dir)
        # The test CSV has warranty_expiry in 2026 which should be in future
        alerts = alert.get_due_alerts(days_threshold=365)
        assert isinstance(alerts, list)

    def test_get_overdue_alerts_csv_mode(self, csv_temp_dir):
        """Test getting overdue alerts in CSV mode."""
        alert = MaintenanceAlert(use_neo4j=False, data_dir=csv_temp_dir)
        alerts = alert.get_overdue_alerts()
        assert isinstance(alerts, list)

    def test_get_alerts_by_department(self, csv_temp_dir):
        """Test filtering alerts by department."""
        alert = MaintenanceAlert(use_neo4j=False, data_dir=csv_temp_dir)
        # Get all alerts first
        all_alerts = alert.get_due_alerts(days_threshold=365)
        if len(all_alerts) > 0:
            # Filter by department
            dept_alerts = alert.get_alerts_by_department("放射科")
            assert all("放射科" in a.department for a in dept_alerts)

    def test_get_alerts_by_priority(self, csv_temp_dir):
        """Test filtering alerts by priority."""
        alert = MaintenanceAlert(use_neo4j=False, data_dir=csv_temp_dir)
        alerts = alert.get_due_alerts(days_threshold=365)
        if len(alerts) > 0:
            critical_alerts = alert.get_alerts_by_priority(AlertPriority.CRITICAL)
            assert all(a.priority == AlertPriority.CRITICAL for a in critical_alerts)


class TestFormatAlertMessage:
    """Tests for format_alert_message function."""

    def test_format_overdue_alert(self):
        """Test formatting an overdue alert message."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-01-01",
            days_remaining=-30,  # 30 days overdue
            is_overdue=True,
            responsible_person="张三",
            department="放射科",
            last_maintenance_date="2025-01-01",
            last_maintenance_type="定期保养",
            last_maintenance_vendor="GE医疗",
        )
        message = format_alert_message(alert)
        assert "CT扫描仪" in message
        assert "已过期 30 天" in message
        assert "放射科" in message
        assert "张三" in message
        assert "GE医疗" in message

    def test_format_due_alert(self):
        """Test formatting a due alert message."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-06-01",
            days_remaining=30,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        message = format_alert_message(alert)
        assert "CT扫描仪" in message
        assert "还剩 30 天" in message
        assert "放射科" in message

    def test_format_alert_without_maintenance_history(self):
        """Test formatting alert without maintenance history."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-06-01",
            days_remaining=30,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        message = format_alert_message(alert)
        assert "CT扫描仪" in message
        assert "最近维保" not in message


class TestFormatBriefAlert:
    """Tests for format_brief_alert function."""

    def test_format_overdue_brief(self):
        """Test formatting overdue brief alert."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-01-01",
            days_remaining=-30,
            is_overdue=True,
            responsible_person="张三",
            department="放射科",
        )
        brief = format_brief_alert(alert)
        # format_brief_alert returns "equipment_name(department)" format
        assert "CT扫描仪" in brief
        assert "放射科" in brief

    def test_format_due_brief(self):
        """Test formatting due brief alert."""
        alert = AlertRecord(
            equipment_id="EQ001",
            equipment_name="CT扫描仪",
            model="CT-001",
            warranty_expiry="2026-06-01",
            days_remaining=30,
            is_overdue=False,
            responsible_person="张三",
            department="放射科",
        )
        brief = format_brief_alert(alert)
        # format_brief_alert returns "equipment_name(department)" format
        assert "CT扫描仪" in brief
        assert "放射科" in brief


class TestGetAlerts:
    """Tests for convenience get_alerts functions."""

    def test_get_alerts_csv_mode(self, csv_temp_dir):
        """Test get_alerts convenience function in CSV mode."""
        alerts = get_alerts(days_threshold=365, use_neo4j=False, data_dir=csv_temp_dir)
        assert isinstance(alerts, list)

    def test_get_overdue_alerts_csv_mode(self, csv_temp_dir):
        """Test get_overdue_alerts convenience function in CSV mode."""
        alerts = get_overdue_alerts(use_neo4j=False, data_dir=csv_temp_dir)
        assert isinstance(alerts, list)
