"""FastAPI REST API 主模块

提供设备生命周期知识图谱的 HTTP API 接口。
包含：
- 健康检查
- 设备查询
- 维保告警
- 耗材追溯
- 自然语言查询
- 统计信息
"""

from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.api.config import get_config
from src.api.models import (
    AlertRecordResponse,
    AlertStatisticsResponse,
    AlertPriorityEnum,
    ConsumableResponse,
    DepartmentStatsResponse,
    EquipmentDetailResponse,
    EquipmentResponse,
    GraphStatsResponse,
    HealthResponse,
    MaintenanceRecordResponse,
    NLQueryRequest,
    NLQueryResponse,
)
from src.alerts.maintenance_alert import MaintenanceAlert, AlertPriority
from src.kg.health import health_check
from src.kg.queries import KnowledgeGraphQueries
from src.loaders import LoaderFactory
from src.nlp.engine import NaturalLanguageEngine


# ==================== Lifespan 管理 ====================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI 应用生命周期管理

    在应用启动时初始化连接池，在应用关闭时清理资源。
    """
    # 启动时执行
    config = get_config()
    # 可以在这里预热连接池
    yield
    # 关闭时执行
    # 清理资源（如连接池）


# ==================== FastAPI 应用实例 ====================


def create_app() -> FastAPI:
    """创建 FastAPI 应用实例

    Returns:
        FastAPI: 配置好的 FastAPI 应用
    """
    config = get_config()

    app = FastAPI(
        title=config.title,
        description=config.description,
        version=config.version,
        lifespan=lifespan,
    )

    # 添加 CORS 中间件
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    register_routes(app)

    return app


# ==================== 路由注册 ====================


def register_routes(app: FastAPI) -> None:
    """注册所有 API 路由

    Args:
        app: FastAPI 应用实例
    """

    @app.get("/health", response_model=HealthResponse, tags=["系统"])
    async def health():
        """健康检查接口

        返回 API 服务状态和 Neo4j 数据库连接状态。
        """
        neo4j_ok = False
        try:
            neo4j_status = health_check()
            neo4j_ok = neo4j_status.healthy
        except Exception:
            neo4j_ok = False

        return HealthResponse(
            status="healthy" if neo4j_ok else "degraded",
            neo4j_connected=neo4j_ok,
            timestamp=datetime.now(),
        )

    @app.get("/equipment", response_model=List[EquipmentResponse], tags=["设备"])
    async def list_equipment(
        department: Optional[str] = Query(None, description="科室名称过滤"),
        limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
    ):
        """查询设备列表

        支持按科室名称过滤，返回设备基本信息列表。
        """
        try:
            queries = KnowledgeGraphQueries()
            if department:
                equipment_list = queries.query_equipment_by_department(department)
            else:
                equipment_list = queries.query_all_equipment(limit=limit)

            return [
                EquipmentResponse(
                    equipment_id=eq.equipment_id,
                    name=eq.name,
                    model=eq.model,
                    purchase_date=eq.purchase_date,
                    warranty_expiry=eq.warranty_expiry,
                    responsible_person=eq.responsible_person,
                    department=eq.department,
                    purchase_amount=eq.purchase_amount,
                    is_under_warranty=eq.is_under_warranty,
                    days_until_warranty_expiry=eq.days_until_warranty_expiry,
                )
                for eq in equipment_list
            ]
        except Exception as e:
            # 降级到 CSV 数据源
            try:
                config = get_config()
                loader = LoaderFactory.create_equipment_loader(config.data_dir)
                equipment_list = loader.load()
                if department:
                    equipment_list = [
                        eq
                        for eq in equipment_list
                        if department.lower() in eq.department.lower()
                    ]
                equipment_list = equipment_list[:limit]
                return [
                    EquipmentResponse(
                        equipment_id=eq.equipment_id,
                        name=eq.name,
                        model=eq.model,
                        purchase_date=eq.purchase_date,
                        warranty_expiry=eq.warranty_expiry,
                        responsible_person=eq.responsible_person,
                        department=eq.department,
                        purchase_amount=eq.purchase_amount,
                        is_under_warranty=eq.is_under_warranty,
                        days_until_warranty_expiry=eq.days_until_warranty_expiry,
                    )
                    for eq in equipment_list
                ]
            except Exception:
                raise HTTPException(status_code=500, detail=f"查询设备列表失败: {str(e)}")

    @app.get("/equipment/{equipment_id}", response_model=EquipmentDetailResponse, tags=["设备"])
    async def get_equipment(equipment_id: str):
        """查询单个设备详情

        返回设备基本信息、维保历史和关联耗材。
        """
        try:
            queries = KnowledgeGraphQueries()
            equipment = queries.query_equipment_by_id(equipment_id)

            if not equipment:
                raise HTTPException(status_code=404, detail=f"设备 {equipment_id} 不存在")

            # 获取维保历史
            maintenance_history = queries.query_equipment_maintenance_history(equipment_id)

            # 获取关联耗材
            consumables = queries.query_consumables_by_equipment_id(equipment_id)

            return EquipmentDetailResponse(
                equipment_id=equipment.equipment_id,
                name=equipment.name,
                model=equipment.model,
                purchase_date=equipment.purchase_date,
                warranty_expiry=equipment.warranty_expiry,
                responsible_person=equipment.responsible_person,
                department=equipment.department,
                purchase_amount=equipment.purchase_amount,
                is_under_warranty=equipment.is_under_warranty,
                days_until_warranty_expiry=equipment.days_until_warranty_expiry,
                maintenance_history=[
                    MaintenanceRecordResponse(
                        record_id=m.get("record_id", ""),
                        equipment_id=equipment_id,
                        maintenance_type=m.get("maintenance_type", ""),
                        maintenance_date=m.get("maintenance_date", ""),
                        vendor=m.get("vendor", ""),
                        cost=float(m.get("cost", 0)),
                        notes=m.get("notes"),
                    )
                    for m in maintenance_history
                ],
                consumables=[
                    ConsumableResponse(
                        consumable_id=c.consumable_id,
                        name=c.name,
                        equipment_model=c.equipment_model,
                        unit=c.unit,
                        unit_price=c.unit_price,
                        supplier_id=c.supplier_id,
                        safety_stock=c.safety_stock,
                    )
                    for c in consumables
                ],
            )
        except HTTPException:
            raise
        except Exception as e:
            # 降级到 CSV 数据源
            try:
                config = get_config()
                data_dir = config.data_dir or "data"
                equipment_loader = LoaderFactory.create_equipment_loader(data_dir)
                equipment_list = equipment_loader.load()
                equipment = next(
                    (eq for eq in equipment_list if eq.equipment_id == equipment_id),
                    None,
                )
                if not equipment:
                    raise HTTPException(status_code=404, detail=f"设备 {equipment_id} 不存在")

                maintenance_loader = LoaderFactory.create_maintenance_loader(data_dir)
                all_maintenance = maintenance_loader.load()
                equipment_maintenance = [
                    m
                    for m in all_maintenance
                    if m.equipment_id == equipment_id
                ]

                consumable_loader = LoaderFactory.create_consumable_loader(data_dir)
                all_consumables = consumable_loader.load()
                equipment_consumables = [
                    c
                    for c in all_consumables
                    if c.equipment_model == equipment.model
                ]

                return EquipmentDetailResponse(
                    equipment_id=equipment.equipment_id,
                    name=equipment.name,
                    model=equipment.model,
                    purchase_date=equipment.purchase_date,
                    warranty_expiry=equipment.warranty_expiry,
                    responsible_person=equipment.responsible_person,
                    department=equipment.department,
                    purchase_amount=equipment.purchase_amount,
                    is_under_warranty=equipment.is_under_warranty,
                    days_until_warranty_expiry=equipment.days_until_warranty_expiry,
                    maintenance_history=[
                        MaintenanceRecordResponse(
                            record_id=m.record_id,
                            equipment_id=m.equipment_id,
                            maintenance_type=m.maintenance_type,
                            maintenance_date=m.maintenance_date,
                            vendor=m.vendor,
                            cost=m.cost,
                            notes=m.notes,
                        )
                        for m in equipment_maintenance
                    ],
                    consumables=[
                        ConsumableResponse(
                            consumable_id=c.consumable_id,
                            name=c.name,
                            equipment_model=c.equipment_model,
                            unit=c.unit,
                            unit_price=c.unit_price,
                            supplier_id=c.supplier_id,
                            safety_stock=c.safety_stock,
                        )
                        for c in equipment_consumables
                    ],
                )
            except HTTPException:
                raise
            except Exception:
                raise HTTPException(status_code=500, detail=f"查询设备详情失败: {str(e)}")

    @app.get("/maintenance/alerts", response_model=List[AlertRecordResponse], tags=["维保"])
    async def get_maintenance_alerts(
        days: int = Query(90, ge=1, le=365, description="查询天数阈值"),
        overdue_only: bool = Query(False, description="是否只返回已过期告警"),
    ):
        """获取维保到期告警列表

        返回指定天数内维保到期的设备告警，支持按科室和优先级筛选。
        """
        try:
            config = get_config()
            alert_manager = MaintenanceAlert(
                use_neo4j=True,
                data_dir=config.data_dir,
            )

            if overdue_only:
                alerts = alert_manager.get_overdue_alerts()
            else:
                alerts = alert_manager.get_due_alerts(days_threshold=days)

            return [
                AlertRecordResponse(
                    equipment_id=a.equipment_id,
                    equipment_name=a.equipment_name,
                    model=a.model,
                    warranty_expiry=a.warranty_expiry,
                    days_remaining=a.days_remaining,
                    is_overdue=a.is_overdue,
                    responsible_person=a.responsible_person,
                    department=a.department,
                    last_maintenance_date=a.last_maintenance_date,
                    last_maintenance_type=a.last_maintenance_type,
                    last_maintenance_vendor=a.last_maintenance_vendor,
                    priority=AlertPriorityEnum.HIGH
                    if a.priority == AlertPriority.CRITICAL
                    else AlertPriorityEnum.MEDIUM
                    if a.priority == AlertPriority.WARNING
                    else AlertPriorityEnum.LOW,
                )
                for a in alerts
            ]
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"查询维保告警失败: {str(e)}")

    @app.get("/maintenance/alerts/stats", response_model=AlertStatisticsResponse, tags=["维保"])
    async def get_alert_statistics(
        days: int = Query(90, ge=1, le=365, description="查询天数阈值"),
    ):
        """获取告警统计信息

        返回告警总数、按优先级分布和按科室分布。
        """
        try:
            config = get_config()
            alert_manager = MaintenanceAlert(
                use_neo4j=True,
                data_dir=config.data_dir,
            )

            alerts = alert_manager.get_due_alerts(days_threshold=days)
            overdue_alerts = alert_manager.get_overdue_alerts()

            critical_count = sum(
                1 for a in alerts if a.priority == AlertPriority.CRITICAL
            )
            warning_count = sum(
                1 for a in alerts if a.priority == AlertPriority.WARNING
            )
            notice_count = sum(1 for a in alerts if a.priority == AlertPriority.NOTICE)

            # 按科室分布
            dept_dist: Dict[str, int] = {}
            for a in alerts:
                dept_dist[a.department] = dept_dist.get(a.department, 0) + 1

            return AlertStatisticsResponse(
                total=len(alerts),
                overdue=len(overdue_alerts),
                critical=critical_count,
                warning=warning_count,
                notice=notice_count,
                department_distribution=dept_dist,
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"查询告警统计失败: {str(e)}")

    @app.get("/consumables", response_model=List[ConsumableResponse], tags=["耗材"])
    async def list_consumables(
        model: Optional[str] = Query(None, description="设备型号过滤"),
        equipment_id: Optional[str] = Query(None, description="设备编号过滤"),
    ):
        """查询耗材列表

        支持按设备型号或设备编号过滤，返回耗材列表。
        """
        try:
            queries = KnowledgeGraphQueries()

            if equipment_id:
                # 先获取设备型号，再查耗材
                equipment = queries.query_equipment_by_id(equipment_id)
                if equipment:
                    consumables = queries.query_consumables_by_equipment_model(
                        equipment.model
                    )
                else:
                    consumables = []
            elif model:
                consumables = queries.query_consumables_by_equipment_model(model)
            else:
                # 返回所有耗材（从 CSV 降级）
                config = get_config()
                data_dir = config.data_dir or "data"
                consumables = LoaderFactory.create_consumable_loader(data_dir).load()

            return [
                ConsumableResponse(
                    consumable_id=c.consumable_id,
                    name=c.name,
                    equipment_model=c.equipment_model,
                    unit=c.unit,
                    unit_price=c.unit_price,
                    supplier_id=c.supplier_id,
                    safety_stock=c.safety_stock,
                )
                for c in consumables
            ]
        except Exception as e:
            # 降级到 CSV 数据源
            try:
                config = get_config()
                data_dir = config.data_dir or "data"
                consumables = LoaderFactory.create_consumable_loader(data_dir).load()

                if model:
                    consumables = [
                        c for c in consumables if model.lower() in c.equipment_model.lower()
                    ]

                return [
                    ConsumableResponse(
                        consumable_id=c.consumable_id,
                        name=c.name,
                        equipment_model=c.equipment_model,
                        unit=c.unit,
                        unit_price=c.unit_price,
                        supplier_id=c.supplier_id,
                        safety_stock=c.safety_stock,
                    )
                    for c in consumables
                ]
            except Exception:
                raise HTTPException(status_code=500, detail=f"查询耗材列表失败: {str(e)}")

    @app.post("/query", response_model=NLQueryResponse, tags=["查询"])
    async def natural_language_query(request: NLQueryRequest):
        """自然语言查询接口

        接收自然语言查询字符串，返回自然语言格式的回答。
        支持查询维保到期、科室设备、耗材追溯、供应商等。
        """
        try:
            config = get_config()
            engine = NaturalLanguageEngine()

            result = engine.query(request.query)

            return NLQueryResponse(
                natural_language_answer=result.natural_language_answer,
                intent=result.intent.value if hasattr(result.intent, "value") else str(result.intent),
                confidence=result.confidence,
                suggestions=result.suggestions or [],
                raw_results=result.raw_results,
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"自然语言查询失败: {str(e)}")

    @app.get("/stats", response_model=GraphStatsResponse, tags=["统计"])
    async def get_graph_stats():
        """获取图谱统计信息

        返回设备总数、维保状态统计和科室分布统计。
        """
        try:
            queries = KnowledgeGraphQueries()
            stats = queries.query_maintenance_statistics()
            dept_stats = queries.query_department_summary()

            return GraphStatsResponse(
                total_equipment=stats.get("total_equipment", 0),
                overdue_count=stats.get("overdue_count", 0),
                due_within_30_days=stats.get("due_within_30_days", 0),
                due_within_90_days=stats.get("due_within_90_days", 0),
                department_stats=[
                    DepartmentStatsResponse(
                        department_id=d.get("department_id", ""),
                        department_name=d.get("department_name", ""),
                        equipment_count=d.get("equipment_count", 0),
                        total_value=d.get("total_value"),
                        overdue_count=d.get("overdue_count", 0),
                    )
                    for d in dept_stats
                ],
            )
        except Exception as e:
            # 降级到 CSV 数据源
            try:
                config = get_config()
                data_dir = config.data_dir or "data"
                equipment_list = LoaderFactory.create_equipment_loader(data_dir).load()

                from datetime import datetime

                today = datetime.now()
                overdue_count = 0
                due_30_count = 0
                due_90_count = 0

                for eq in equipment_list:
                    try:
                        expiry = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
                        days_left = (expiry - today).days
                        if days_left < 0:
                            overdue_count += 1
                        elif days_left <= 30:
                            due_30_count += 1
                        elif days_left <= 90:
                            due_90_count += 1
                    except Exception:
                        continue

                # 按科室统计
                dept_map: Dict[str, Dict[str, Any]] = {}
                for eq in equipment_list:
                    dept = eq.department
                    if dept not in dept_map:
                        dept_map[dept] = {
                            "department_id": "",
                            "department_name": dept,
                            "equipment_count": 0,
                            "total_value": 0.0,
                            "overdue_count": 0,
                        }
                    dept_map[dept]["equipment_count"] += 1
                    dept_map[dept]["total_value"] = (
                        dept_map[dept].get("total_value", 0) + eq.purchase_amount
                    )
                    try:
                        expiry = datetime.strptime(eq.warranty_expiry, "%Y-%m-%d")
                        if (expiry - today).days < 0:
                            dept_map[dept]["overdue_count"] = (
                                dept_map[dept].get("overdue_count", 0) + 1
                            )
                    except Exception:
                        pass

                return GraphStatsResponse(
                    total_equipment=len(equipment_list),
                    overdue_count=overdue_count,
                    due_within_30_days=due_30_count,
                    due_within_90_days=due_90_count,
                    department_stats=[
                        DepartmentStatsResponse(
                            department_id=v["department_id"],
                            department_name=k,
                            equipment_count=v["equipment_count"],
                            total_value=v["total_value"],
                            overdue_count=v["overdue_count"],
                        )
                        for k, v in dept_map.items()
                    ],
                )
            except Exception:
                raise HTTPException(status_code=500, detail=f"查询统计信息失败: {str(e)}")


# ==================== 应用实例 ====================


app = create_app()


# ==================== 便捷运行函数 ====================


if __name__ == "__main__":
    import uvicorn

    config = get_config()
    uvicorn.run(
        "src.api.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
    )
