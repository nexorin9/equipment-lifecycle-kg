# 医疗设备生命周期知识图谱 (Medical-Equipment-Lifecycle-KG)

基于 Neo4j 的医疗设备全生命周期知识图谱，支持自然语言查询设备维保状态、耗材追溯、供应商管理。

## 项目概述

本项目读取设备台账、维保记录、耗材库存、供应商合同数据，构建 Neo4j 属性图知识图谱，支持临床工程师用自然语言查询「哪些设备90天内维保到期」「某型号设备使用哪些耗材及供应商」，并自动生成维保计划提醒。

**核心功能**：
- 批量从 CSV 加载设备、维保、耗材、供应商数据到 Neo4j 图谱
- CLI 批量查询（按科室、按型号、按维保状态）
- 自然语言查询接口（"哪些设备90天内维保到期？"）
- 维保到期告警与催办清单
- Streamlit 可视化仪表盘
- FastAPI REST API

## 技术栈

- **图数据库**：Neo4j
- **后端**：Python 3.10+, FastAPI, Click CLI
- **前端**：Streamlit + Pyvis
- **NLP**：sentence-transformers + FAISS
- **数据处理**：pandas, pydantic

## 目录结构

```
equipment-lifecycle-kg/
├── data/                    # 示例数据 CSV
├── src/
│   ├── models/             # 数据模型定义
│   ├── loaders/            # CSV 数据加载器
│   ├── kg/                 # Neo4j 知识图谱操作
│   ├── pipelines/          # 构建流水线
│   ├── cli/                # CLI 命令
│   │   └── commands/       # CLI 子命令
│   ├── nlp/                # 自然语言处理
│   ├── alerts/             # 维保告警
│   ├── api/                # FastAPI 接口
│   ├── web/                # Streamlit 前端
│   │   └── pages/          # Web 页面
│   └── visualization/       # 图谱可视化
├── logs/                   # 日志目录
├── tests/                  # 单元测试
├── requirements.txt
├── pyproject.toml
├── kgctl.py                # CLI 入口脚本
├── QUICKSTART.md           # 5分钟快速上手
├── FAQ.md                  # 常见问题
├── ARCHITECTURE.md         # 系统架构
├── API.md                  # API 接口文档
└── README.md
```

## 详细文档

| 文档 | 说明 |
|------|------|
| [QUICKSTART.md](QUICKSTART.md) | 5 分钟快速上手指南 |
| [FAQ.md](FAQ.md) | 常见问题解答 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | 系统架构和模块说明 |
| [API.md](API.md) | REST API 详细接口文档 |
| [data/README.md](data/README.md) | 数据文件格式说明 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 Neo4j 连接（可选）

系统支持两种运行模式：
- **Neo4j 模式**：使用图数据库，支持完整功能（推荐）
- **CSV 降级模式**：不使用 Neo4j，功能略有受限

如使用 Neo4j，创建 `.env` 文件：

```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
API_PORT=8000
```

### 3. 构建知识图谱（Neo4j 模式需要）

```bash
# 使用 kgctl 入口脚本
python kgctl.py build --data data/

# 或使用模块方式
python -m equipment_lifecycle_kg build --data data/
```

### 4. CLI 命令

```bash
# === 构建图谱 ===
python kgctl.py build --data data/              # 从 CSV 构建图谱
python kgctl.py build --data data/ --no-clear   # 增量构建

# === 查询命令 ===
python kgctl.py query --all-equipment            # 查询所有设备
python kgctl.py query --dept 内科                # 按科室查询
python kgctl.py query --equipment-id EQ001       # 按编号查询设备详情
python kgctl.py query --equipment-model CT-2020  # 按型号查耗材

# === 维保告警 ===
python kgctl.py alert --days 90                  # 90天内到期预警
python kgctl.py alert --overdue                   # 已过期设备
python kgctl.py alert --all                       # 显示所有状态

# === 自然语言查询 ===
python kgctl.py nl --query "哪些设备90天内维保到期"
python kgctl.py nl --query "内科有哪些设备"
python kgctl.py nl --query "CT设备使用哪些耗材"

# === 统计信息 ===
python kgctl.py stats

# === 重置图谱 ===
python kgctl.py reset

# === 输出格式 ===
python kgctl.py --output-format json query --all-equipment  # JSON 格式输出
```

### 5. 启动 Web 界面

```bash
# FastAPI 服务（API 端口 8000）
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Streamlit 仪表盘（Web 端口 8501）
streamlit run src/web/app.py
```

访问：
- API 文档：http://localhost:8000/docs（Swagger UI）
- Web 仪表盘：http://localhost:8501

## 数据说明

| 文件 | 说明 |
|------|------|
| equipment_ledger.csv | 设备台账 |
| maintenance_records.csv | 维保记录 |
| consumables.csv | 耗材库存 |
| supplier_contracts.csv | 供应商合同 |
| departments.csv | 科室信息 |

详见 [data/README.md](data/README.md)

## 使用场景

- **临床工程师**：快速查询设备维保状态，生成催办清单
- **设备科**：耗材追溯，供应商管理
- **信息科**：集成平台知识图谱构建
- **管理层**：设备资产统计与预测

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
