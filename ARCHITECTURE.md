# 系统架构文档

本文档介绍医疗设备生命周期知识图谱的系统架构、模块设计和数据流。

---

## 系统架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         用户交互层                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐           │
│  │   CLI 终端    │  │  Streamlit   │  │  FastAPI    │           │
│  │   (kgctl)    │  │   Web UI     │  │   REST API  │           │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘           │
│         │                 │                 │                   │
│  ┌──────┴─────────────────┴─────────────────┴───────┐         │
│  │                    NLP 引擎层                        │         │
│  │  ┌────────────────┐  ┌────────────────────────┐   │         │
│  │  │  意图分类器     │  │  Embedding 语义搜索    │   │         │
│  │  │ (intent.py)    │  │  (embedding.py)        │   │         │
│  │  └────────────────┘  └────────────────────────┘   │         │
│  │  ┌────────────────────────────────────────────┐   │         │
│  │  │        自然语言查询引擎 (engine.py)          │   │         │
│  │  └────────────────────────────────────────────┘   │         │
│  └──────────────────────────┬────────────────────────┘         │
│                             │                                  │
│  ┌──────────────────────────┴────────────────────────┐        │
│  │                    业务逻辑层                         │        │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐    │        │
│  │  │  知识图谱   │  │   告警     │  │  数据加载   │    │        │
│  │  │  操作层     │  │   模块     │  │    器      │    │        │
│  │  │(kg/queries)│  │(alerts/)   │  │(loaders/)  │    │        │
│  │  └────────────┘  └────────────┘  └────────────┘    │        │
│  │  ┌────────────────────────────────────────────┐   │        │
│  │  │            图谱构建流水线 (pipelines/)       │   │        │
│  │  └────────────────────────────────────────────┘   │        │
│  └──────────────────────────┬────────────────────────┘        │
│                             │                                  │
│  ┌──────────────────────────┴────────────────────────┐        │
│  │                    数据持久层                         │        │
│  │  ┌─────────────────┐    ┌─────────────────┐       │        │
│  │  │  Neo4j 图数据库  │    │   CSV 文件      │       │        │
│  │  │                 │    │  (data/)        │       │        │
│  │  └─────────────────┘    └─────────────────┘       │        │
│  └───────────────────────────────────────────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 模块说明

### 1. 数据模型层 (`src/models/`)

定义所有核心业务实体的数据结构：

| 模块 | 说明 |
|------|------|
| `equipment.py` | 设备实体（Equipment），含设备编号、名称、型号、购置日期、维保到期日等 |
| `maintenance.py` | 维保记录实体（MaintenanceRecord） |
| `consumable.py` | 耗材实体（Consumable） |
| `supplier.py` | 供应商（Supplier）和合同（Contract）实体 |
| `department.py` | 科室实体（Department） |
| `base.py` | 数据类基类，含 `from_dict()` 工厂方法 |

### 2. 数据加载层 (`src/loaders/`)

负责从 CSV 文件读取数据并转换为 Python 对象：

| 模块 | 说明 |
|------|------|
| `base_loader.py` | 加载器基类，定义 `load()` 接口 |
| `equipment_loader.py` | 加载设备台账 |
| `maintenance_loader.py` | 加载维保记录 |
| `consumable_loader.py` | 加载耗材目录 |
| `supplier_loader.py` | 加载供应商合同和科室信息 |
| `loader_factory.py` | 工厂类，根据文件类型返回对应加载器 |

### 3. 知识图谱层 (`src/kg/`)

核心模块，负责 Neo4j 连接和图谱操作：

| 模块 | 说明 |
|------|------|
| `config.py` | Neo4j 连接配置，支持 .env 读取 |
| `connection.py` | Neo4j 连接池管理 |
| `health.py` | 健康检查函数 |
| `exceptions.py` | 自定义异常类 |
| `nodes.py` | 节点模板定义 |
| `relations.py` | 关系类型定义（BELONGS_TO, USES, SUPPLIES 等） |
| `schema.py` | 索引和约束定义 |
| `mapper.py` | 数据对象 → Cypher 参数映射 |
| `operations.py` | 节点 CRUD 操作类 |
| `queries.py` | 预定义 Cypher 查询函数 |

### 4. 流水线层 (`src/pipelines/`)

端到端数据处理流程：

| 模块 | 说明 |
|------|------|
| `build_graph.py` | 完整图谱构建流水线：加载数据→创建节点→创建关系 |
| `reset_graph.py` | 重置图谱函数 |

### 5. NLP 层 (`src/nlp/`)

自然语言处理引擎：

| 模块 | 说明 |
|------|------|
| `intent.py` | 意图分类器（IntentClassifier），识别查询类型 |
| `patterns.py` | 正则表达式模式库，用于关键词提取 |
| `embedding.py` | 基于 sentence-transformers 的语义搜索 |
| `hybrid_search.py` | 混合搜索（规则 + 语义） |
| `engine.py` | 自然语言查询主引擎，整合各组件 |

### 6. 告警层 (`src/alerts/`)

维保到期预警：

| 模块 | 说明 |
|------|------|
| `maintenance_alert.py` | 维保告警类，生成告警记录 |
| `report.py` | 告警报告生成，支持 Markdown |

### 7. API 层 (`src/api/`)

FastAPI REST 接口：

| 模块 | 说明 |
|------|------|
| `main.py` | FastAPI 应用，含所有路由定义 |
| `models.py` | Pydantic 请求/响应模型 |
| `config.py` | API 服务配置 |

### 8. Web 层 (`src/web/`)

Streamlit 可视化前端：

| 模块 | 说明 |
|------|------|
| `app.py` | Streamlit 应用主入口 |
| `components.py` | 可复用组件（设备卡片、告警横幅等） |
| `pages/` | 各功能页面 |
| `pages/equipment_page.py` | 设备列表页面 |
| `pages/maintenance_page.py` | 维保记录和告警页面 |
| `pages/consumables_page.py` | 耗材追溯页面 |
| `pages/graph_viz_page.py` | 图谱可视化页面 |
| `pages/nl_query_page.py` | 自然语言查询页面 |
| `pages/stats_page.py` | 统计概览页面 |

### 9. 可视化层 (`src/visualization/`)

图谱可视化组件：

| 模块 | 说明 |
|------|------|
| `graph_visualizer.py` | 基于 pyvis 的图谱渲染器 |
| `export.py` | 导出 HTML/PNG 功能 |
| `styles.py` | 图谱样式配置 |

### 10. CLI 层 (`src/cli/`)

命令行工具：

| 模块 | 说明 |
|------|------|
| `main.py` | Click 根命令，含全局选项 |
| `formatter.py` | 输出格式化（表格/JSON） |
| `commands/build.py` | build 子命令 |
| `commands/query.py` | query 子命令 |
| `commands/reset.py` | reset 子命令 |
| `commands/stats.py` | stats 子命令 |
| `commands/alert.py` | alert 子命令 |
| `commands/nl.py` | nl（自然语言）子命令 |

---

## 数据流

### 构建流程

```
CSV 文件
    ↓
LoaderFactory.create_*_loader() 加载
    ↓
Python 对象列表 (List[Equipment], List[MaintenanceRecord], ...)
    ↓
GraphOperations.create_*_node() 创建节点
    ↓
create_*_relations() 创建关系
    ↓
Neo4j 图数据库
```

### 查询流程

```
用户查询（CLI/API/Web）
    ↓
NLP Engine（意图分类）
    ↓
KnowledgeGraphQueries 执行 Cypher
    ↓
结果格式化（表格/JSON）
    ↓
返回用户
```

### 降级机制

```
CLI/API 请求
    ↓
尝试 Neo4j 连接
    ↓ (失败)
降级到 CSV 数据源
    ↓
Loader 加载 CSV
    ↓
内存计算
    ↓
返回结果
```

---

## 知识图谱模型

### 节点类型

| 节点 | 属性 | 对应 CSV |
|------|------|----------|
| Equipment | equipment_id, name, model, purchase_date, warranty_expiry, ... | equipment_ledger.csv |
| Maintenance | record_id, maintenance_type, maintenance_date, vendor, cost, ... | maintenance_records.csv |
| Consumable | consumable_id, name, equipment_model, unit, unit_price, ... | consumables.csv |
| Supplier | supplier_id, name, ... | supplier_contracts.csv |
| Contract | contract_id, content, signed_date, expiry_date, ... | supplier_contracts.csv |
| Department | department_id, name, staff_count, bed_count | departments.csv |

### 关系类型

| 关系 | 方向 | 说明 |
|------|------|------|
| BELONGS_TO | Equipment → Department | 设备归属科室 |
| LOCATED_AT | Equipment → Department | 设备所在科室 |
| MAINTAINS | Maintenance → Equipment | 维保记录关联设备 |
| DONE_BY | Maintenance → Supplier | 维保由供应商执行 |
| USES | Equipment → Consumable | 设备使用耗材 |
| SUPPLIES | Supplier → Consumable | 供应商供应耗材 |
| HAS_CONTRACT | Supplier → Contract | 供应商有合同 |

---

## 扩展指南

### 添加新的数据实体

1. 在 `src/models/` 创建新的数据类
2. 在 `src/loaders/` 创建对应的加载器
3. 在 `src/kg/nodes.py` 添加节点模板
4. 在 `src/kg/operations.py` 添加 CRUD 操作
5. 在 CLI 和 API 中添加对应命令

### 添加新的查询类型

1. 在 `src/kg/queries.py` 实现查询函数
2. 在 `src/nlp/intent.py` 添加意图类型
3. 在 `src/nlp/engine.py` 添加处理逻辑

### 添加新的可视化页面

1. 在 `src/web/pages/` 创建新页面文件
2. 在 `src/web/app.py` 注册页面路由