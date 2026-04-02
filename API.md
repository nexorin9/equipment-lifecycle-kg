# API 接口文档

本文档详细说明医疗设备生命周期知识图谱 REST API 的所有接口。

## 基本信息

- **基础 URL**：`http://localhost:8000`
- **API 文档**：`http://localhost:8000/docs`（Swagger UI）
- **备用文档**：`http://localhost:8000/redoc`

## 认证方式

当前版本未实现认证机制，建议在生产环境中通过网关（如 Nginx）配置 Basic Auth 或 JWT 认证。

---

## 接口列表

### 系统接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |

### 设备接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/equipment` | 查询设备列表 |
| GET | `/equipment/{equipment_id}` | 查询单个设备详情 |

### 维保接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/maintenance/alerts` | 获取维保到期告警 |
| GET | `/maintenance/alerts/stats` | 获取告警统计 |

### 耗材接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/consumables` | 查询耗材列表 |

### 查询接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/query` | 自然语言查询 |

### 统计接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/stats` | 获取图谱统计 |

---

## 详细接口

### GET /health

健康检查接口，返回 API 服务状态和 Neo4j 连接状态。

**请求示例**

```bash
curl http://localhost:8000/health
```

**响应示例**

```json
{
  "status": "healthy",
  "neo4j_connected": true,
  "timestamp": "2026-04-02T10:30:00"
}
```

**响应字段**

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 服务状态：`healthy`（正常）或 `degraded`（降级） |
| neo4j_connected | boolean | Neo4j 连接状态 |
| timestamp | string | 当前时间（ISO 8601 格式） |

---

### GET /equipment

查询设备列表，支持按科室过滤。

**请求参数**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| department | string | 否 | 科室名称（模糊匹配） |
| limit | integer | 否 | 返回数量限制，默认 100，最大 1000 |

**请求示例**

```bash
# 获取所有设备（限制 50 条）
curl "http://localhost:8000/equipment?limit=50"

# 查询内科设备
curl "http://localhost:8000/equipment?department=内科"
```

**响应示例**

```json
[
  {
    "equipment_id": "EQ001",
    "name": "数字化X光机（DR）",
    "model": "Philips DigitalDiagnost C",
    "purchase_date": "2021-03-15",
    "warranty_expiry": "2026-03-14",
    "responsible_person": "张伟",
    "department": "放射科",
    "purchase_amount": 2800000,
    "is_under_warranty": true,
    "days_until_warranty_expiry": 347
  }
]
```

**响应字段**

| 字段 | 类型 | 说明 |
|------|------|------|
| equipment_id | string | 设备编号 |
| name | string | 设备名称 |
| model | string | 设备型号 |
| purchase_date | string | 购置日期（YYYY-MM-DD） |
| warranty_expiry | string | 维保到期日（YYYY-MM-DD） |
| responsible_person | string | 责任人 |
| department | string | 科室 |
| purchase_amount | number | 购置金额（元） |
| is_under_warranty | boolean | 是否在保 |
| days_until_warranty_expiry | integer | 距离维保到期的天数 |

---

### GET /equipment/{equipment_id}

查询单个设备详情，包含维保历史和关联耗材。

**路径参数**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| equipment_id | string | 是 | 设备编号 |

**请求示例**

```bash
curl http://localhost:8000/equipment/EQ001
```

**响应示例**

```json
{
  "equipment_id": "EQ001",
  "name": "数字化X光机（DR）",
  "model": "Philips DigitalDiagnost C",
  "purchase_date": "2021-03-15",
  "warranty_expiry": "2026-03-14",
  "responsible_person": "张伟",
  "department": "放射科",
  "purchase_amount": 2800000,
  "is_under_warranty": true,
  "days_until_warranty_expiry": 347,
  "maintenance_history": [
    {
      "record_id": "MR001",
      "equipment_id": "EQ001",
      "maintenance_type": "定期保养",
      "maintenance_date": "2024-03-10",
      "vendor": "飞利浦医疗",
      "cost": 0,
      "notes": "年度预防性保养"
    }
  ],
  "consumables": [
    {
      "consumable_id": "CON001",
      "name": "DR平板探测器",
      "equipment_model": "Philips DigitalDiagnost C",
      "unit": "个",
      "unit_price": 85000,
      "supplier_id": "SUP001",
      "safety_stock": 2
    }
  ]
}
```

---

### GET /maintenance/alerts

获取维保到期告警列表。

**请求参数**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| days | integer | 否 | 90 | 查询天数阈值（1-365） |
| overdue_only | boolean | 否 | false | 是否只返回已过期告警 |

**请求示例**

```bash
# 查询 30 天内到期
curl "http://localhost:8000/maintenance/alerts?days=30"

# 查询已过期
curl "http://localhost:8000/maintenance/alerts?overdue_only=true"
```

**响应示例**

```json
[
  {
    "equipment_id": "EQ003",
    "equipment_name": "CT扫描机",
    "model": "GE Optima CT660",
    "warranty_expiry": "2026-01-15",
    "days_remaining": -47,
    "is_overdue": true,
    "responsible_person": "李明",
    "department": "放射科",
    "last_maintenance_date": "2025-01-10",
    "last_maintenance_type": "定期保养",
    "last_maintenance_vendor": "GE医疗",
    "priority": "HIGH"
  }
]
```

**priority 枚举值**

| 值 | 说明 |
|-----|------|
| HIGH | 紧急（已过期或 7 天内到期） |
| MEDIUM | 警告（15-30 天内到期） |
| LOW | 提示（30 天以上到期） |

---

### GET /maintenance/alerts/stats

获取告警统计信息。

**请求参数**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| days | integer | 否 | 90 | 查询天数阈值（1-365） |

**请求示例**

```bash
curl "http://localhost:8000/maintenance/alerts/stats?days=90"
```

**响应示例**

```json
{
  "total": 12,
  "overdue": 2,
  "critical": 3,
  "warning": 5,
  "notice": 4,
  "department_distribution": {
    "放射科": 5,
    "内科": 3,
    "外科": 4
  }
}
```

---

### GET /consumables

查询耗材列表。

**请求参数**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| model | string | 否 | 设备型号（精确匹配） |
| equipment_id | string | 否 | 设备编号（自动查找该设备型号对应的耗材） |

**请求示例**

```bash
# 查询某型号设备耗材
curl "http://localhost:8000/consumables?model=Philips%20DigitalDiagnost%20C"

# 查询某设备关联耗材
curl "http://localhost:8000/consumables?equipment_id=EQ001"
```

**响应示例**

```json
[
  {
    "consumable_id": "CON001",
    "name": "DR平板探测器",
    "equipment_model": "Philips DigitalDiagnost C",
    "unit": "个",
    "unit_price": 85000,
    "supplier_id": "SUP001",
    "safety_stock": 2
  }
]
```

---

### POST /query

自然语言查询接口。

**请求头**

```
Content-Type: application/json
```

**请求体**

```json
{
  "query": "哪些设备90天内维保到期"
}
```

**请求示例**

```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "哪些设备90天内维保到期"}'
```

**响应示例**

```json
{
  "natural_language_answer": "根据查询结果，有 5 台设备在 90 天内维保到期：\n1. 数字化X光机（DR）- 放射科 - 剩余 45 天\n2. CT扫描机 - 放射科 - 剩余 67 天\n...",
  "intent": "MAINTENANCE_DUE",
  "confidence": 0.95,
  "suggestions": [
    "查看所有设备列表",
    "生成维保计划"
  ],
  "raw_results": [...]
}
```

**intent 枚举值**

| 值 | 说明 |
|-----|------|
| EQUIPMENT_BY_DEPT | 按科室查设备 |
| MAINTENANCE_DUE | 维保到期查询 |
| CONSUMABLE_BY_MODEL | 按型号查耗材 |
| SUPPLIER_BY_CONSUMABLE | 按耗材查供应商 |
| MULTI_HOP | 多跳查询 |
| UNKNOWN | 未知意图 |

---

### GET /stats

获取图谱统计信息。

**请求示例**

```bash
curl http://localhost:8000/stats
```

**响应示例**

```json
{
  "total_equipment": 15,
  "overdue_count": 2,
  "due_within_30_days": 3,
  "due_within_90_days": 5,
  "department_stats": [
    {
      "department_id": "DEPT001",
      "department_name": "放射科",
      "equipment_count": 5,
      "total_value": 12500000,
      "overdue_count": 1
    }
  ]
}
```

---

## 错误响应

### 错误格式

```json
{
  "detail": "设备 EQ999 不存在"
}
```

### HTTP 状态码

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

### 常见错误

| 状态码 | detail | 说明 |
|--------|--------|------|
| 404 | 设备 {equipment_id} 不存在 | 设备编号不存在 |
| 500 | 查询设备列表失败: {error} | 数据库查询错误 |
| 500 | 自然语言查询失败: {error} | NLP 处理错误 |

---

## 客户端示例

### Python (requests)

```python
import requests

BASE_URL = "http://localhost:8000"

# 健康检查
resp = requests.get(f"{BASE_URL}/health")
print(resp.json())

# 查询设备
resp = requests.get(f"{BASE_URL}/equipment", params={"department": "内科"})
print(resp.json())

# 自然语言查询
resp = requests.post(
    f"{BASE_URL}/query",
    json={"query": "哪些设备90天内维保到期"}
)
print(resp.json())
```

### JavaScript (fetch)

```javascript
const BASE_URL = "http://localhost:8000";

// 健康检查
const health = await fetch(`${BASE_URL}/health`);
console.log(await health.json());

// 查询设备
const equipment = await fetch(`${BASE_URL}/equipment?department=内科`);
console.log(await equipment.json());

// 自然语言查询
const result = await fetch(`${BASE_URL}/query`, {
  method: "POST",
  headers: {"Content-Type": "application/json"},
  body: JSON.stringify({query: "哪些设备90天内维保到期"})
});
console.log(await result.json());
```

---

## 限流与性能

当前版本未实现限流机制。在生产环境中建议：

- 通过 API 网关配置限流
- 对大量查询使用分页（`limit` 参数）
- 对实时性要求不高的场景使用缓存