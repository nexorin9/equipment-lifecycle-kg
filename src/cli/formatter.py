"""CLI 输出格式化模块 - 支持表格和 JSON 两种输出格式"""

import json
from typing import Any, Dict, List

from rich.console import Console
from rich.table import Table
from rich.json import JSON


console = Console()


class OutputFormatter:
    """输出格式化器

    支持表格和 JSON 两种输出格式。
    """

    def __init__(self, output_format: str = "table"):
        """初始化格式化器

        Args:
            output_format: 输出格式，"table" 或 "json"
        """
        self.output_format = output_format

    def print_equipment_list(self, equipment_list: List[Dict[str, Any]]) -> None:
        """打印设备列表

        Args:
            equipment_list: 设备列表
        """
        if not equipment_list:
            console.print("[yellow]没有找到设备[/yellow]")
            return

        if self.output_format == "json":
            console.print(JSON(json.dumps(equipment_list, ensure_ascii=False, indent=2)))
        else:
            table = Table(title="设备列表", show_header=True, header_style="bold magenta")
            table.add_column("设备编号", style="cyan")
            table.add_column("名称", style="green")
            table.add_column("型号", style="blue")
            table.add_column("科室", style="yellow")
            table.add_column("责任人", style="white")
            table.add_column("维保到期", style="red")

            for eq in equipment_list:
                table.add_row(
                    eq.get("equipment_id", ""),
                    eq.get("name", ""),
                    eq.get("model", ""),
                    eq.get("department", ""),
                    eq.get("responsible_person", ""),
                    eq.get("warranty_expiry", ""),
                )
            console.print(table)

    def print_maintenance_alerts(
        self, alerts: List[Dict[str, Any]], title: str = "维保到期预警"
    ) -> None:
        """打印维保到期预警列表

        Args:
            alerts: 预警列表
            title: 表格标题
        """
        if not alerts:
            console.print("[green]没有即将到期的维保[/green]")
            return

        if self.output_format == "json":
            console.print(JSON(json.dumps(alerts, ensure_ascii=False, indent=2)))
        else:
            table = Table(title=title, show_header=True, header_style="bold red")
            table.add_column("设备编号", style="cyan")
            table.add_column("设备名称", style="green")
            table.add_column("型号", style="blue")
            table.add_column("维保到期", style="yellow")
            table.add_column("剩余天数", style="white")

            for alert in alerts:
                days_remaining = alert.get("days_remaining", 0)
                is_overdue = alert.get("is_overdue", False)

                if is_overdue:
                    days_str = f"[red]已过期 {abs(days_remaining)} 天[/red]"
                elif days_remaining <= 7:
                    days_str = f"[red]{days_remaining} 天[/red]"
                elif days_remaining <= 30:
                    days_str = f"[yellow]{days_remaining} 天[/yellow]"
                else:
                    days_str = f"[green]{days_remaining} 天[/green]"

                table.add_row(
                    alert.get("equipment_id", ""),
                    alert.get("equipment_name", ""),
                    alert.get("model", ""),
                    alert.get("warranty_expiry", ""),
                    days_str,
                )
            console.print(table)

    def print_consumables(self, consumables: List[Dict[str, Any]]) -> None:
        """打印耗材列表

        Args:
            consumables: 耗材列表
        """
        if not consumables:
            console.print("[yellow]没有找到耗材[/yellow]")
            return

        if self.output_format == "json":
            console.print(JSON(json.dumps(consumables, ensure_ascii=False, indent=2)))
        else:
            table = Table(title="耗材列表", show_header=True, header_style="bold cyan")
            table.add_column("耗材编号", style="cyan")
            table.add_column("名称", style="green")
            table.add_column("适用型号", style="blue")
            table.add_column("单位", style="white")
            table.add_column("单价", style="yellow")
            table.add_column("供应商编号", style="magenta")

            for c in consumables:
                table.add_row(
                    c.get("consumable_id", ""),
                    c.get("name", ""),
                    c.get("equipment_model", ""),
                    c.get("unit", ""),
                    str(c.get("unit_price", "")),
                    c.get("supplier_id", ""),
                )
            console.print(table)

    def print_suppliers(self, suppliers: List[Dict[str, Any]]) -> None:
        """打印供应商列表

        Args:
            suppliers: 供应商列表
        """
        if not suppliers:
            console.print("[yellow]没有找到供应商[/yellow]")
            return

        if self.output_format == "json":
            console.print(JSON(json.dumps(suppliers, ensure_ascii=False, indent=2)))
        else:
            table = Table(title="供应商列表", show_header=True, header_style="bold green")
            table.add_column("供应商编号", style="cyan")
            table.add_column("名称", style="green")

            for s in suppliers:
                table.add_row(
                    s.get("supplier_id", ""),
                    s.get("name", ""),
                )
            console.print(table)

    def print_stats(self, stats: Dict[str, Any]) -> None:
        """打印统计信息

        Args:
            stats: 统计信息字典
        """
        if self.output_format == "json":
            console.print(JSON(json.dumps(stats, ensure_ascii=False, indent=2)))
        else:
            table = Table(title="图谱统计", show_header=False)
            table.add_column("指标", style="cyan")
            table.add_column("数值", style="magenta")

            if "nodes" in stats:
                for label, count in stats["nodes"].items():
                    if label != "total":
                        table.add_row(f"节点 - {label}", str(count))
                if "total" in stats["nodes"]:
                    table.add_row("[bold]节点总计[/bold]", str(stats["nodes"]["total"]))

            if "relations" in stats:
                for rel_type, count in stats["relations"].items():
                    if rel_type != "total":
                        table.add_row(f"关系 - {rel_type}", str(count))
                if "total" in stats["relations"]:
                    table.add_row("[bold]关系总计[/bold]", str(stats["relations"]["total"]))

            if "maintenance" in stats:
                maint = stats["maintenance"]
                table.add_row("维保 - 总设备数", str(maint.get("total_equipment", 0)))
                table.add_row("[red]维保 - 已过期[/red]", str(maint.get("overdue_count", 0)))
                table.add_row("[yellow]维保 - 30天内到期[/yellow]", str(maint.get("due_within_30_days", 0)))
                table.add_row("[yellow]维保 - 90天内到期[/yellow]", str(maint.get("due_within_90_days", 0)))

            console.print(table)

    def print_department_stats(self, dept_stats: List[Dict[str, Any]]) -> None:
        """打印科室统计信息

        Args:
            dept_stats: 科室统计数据列表
        """
        if not dept_stats:
            console.print("[yellow]没有科室统计数据[/yellow]")
            return

        if self.output_format == "json":
            console.print(JSON(json.dumps(dept_stats, ensure_ascii=False, indent=2)))
        else:
            table = Table(title="科室设备统计", show_header=True, header_style="bold cyan")
            table.add_column("科室编号", style="cyan")
            table.add_column("科室名称", style="green")
            table.add_column("设备数量", style="yellow", justify="right")

            for ds in dept_stats:
                table.add_row(
                    ds.get("department_id", ""),
                    ds.get("department_name", ""),
                    str(ds.get("equipment_count", 0)),
                )
            console.print(table)

    def print_build_result(self, result: Dict[str, Any]) -> None:
        """打印图谱构建结果

        Args:
            result: 构建结果字典
        """
        if self.output_format == "json":
            console.print(JSON(json.dumps(result, ensure_ascii=False, indent=2)))
        else:
            success = result.get("success", False)
            message = result.get("message", "")

            if success:
                console.print(f"[green]✓ {message}[/green]")
            else:
                console.print(f"[red]✗ {message}[/red]")

            duration = result.get("duration_seconds", 0)
            console.print(f"\n[cyan]耗时:[/cyan] {duration} 秒")

            if "nodes" in result:
                nodes = result["nodes"]
                console.print(f"[cyan]节点总数:[/cyan] {nodes.get('total', 0)}")
                console.print(f"  - 设备: {nodes.get('equipment', 0)}")
                console.print(f"  - 维保记录: {nodes.get('maintenance', 0)}")
                console.print(f"  - 耗材: {nodes.get('consumables', 0)}")
                console.print(f"  - 供应商: {nodes.get('suppliers', 0)}")
                console.print(f"  - 合同: {nodes.get('contracts', 0)}")
                console.print(f"  - 科室: {nodes.get('departments', 0)}")

            if "relations" in result:
                rels = result["relations"]
                console.print(f"[cyan]关系总数:[/cyan] {rels.get('total', 0)}")
                console.print(f"  - 设备-维保: {rels.get('equipment_maintenance', 0)}")
                console.print(f"  - 设备-耗材: {rels.get('equipment_consumable', 0)}")
                console.print(f"  - 供应商-耗材: {rels.get('supplier_consumable', 0)}")
                console.print(f"  - 设备-科室: {rels.get('equipment_department', 0)}")
                console.print(f"  - 合同-供应商: {rels.get('contract_supplier', 0)}")

            if result.get("errors"):
                console.print("\n[red]错误:[/red]")
                for err in result["errors"]:
                    console.print(f"  - {err}")

    def print_nl_result(self, query: str, result: str) -> None:
        """打印自然语言查询结果

        Args:
            query: 用户查询
            result: 查询结果文本
        """
        console.print(f"\n[bold cyan]查询:[/bold cyan] {query}")
        console.print("\n[bold green]结果:[/bold green]")
        console.print(result)

    def print_success(self, message: str) -> None:
        """打印成功消息

        Args:
            message: 成功消息
        """
        console.print(f"[green]✓ {message}[/green]")

    def print_error(self, message: str) -> None:
        """打印错误消息

        Args:
            message: 错误消息
        """
        console.print(f"[red]✗ {message}[/red]")

    def print_warning(self, message: str) -> None:
        """打印警告消息

        Args:
            message: 警告消息
        """
        console.print(f"[yellow]⚠ {message}[/yellow]")

    def print_info(self, message: str) -> None:
        """打印信息消息

        Args:
            message: 信息消息
        """
        console.print(f"[blue]ℹ {message}[/blue]")


def get_formatter(output_format: str = "table") -> OutputFormatter:
    """获取格式化器实例

    Args:
        output_format: 输出格式

    Returns:
        OutputFormatter: 格式化器实例
    """
    return OutputFormatter(output_format=output_format)
