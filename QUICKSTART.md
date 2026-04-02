# 5 分钟快速上手

本指南帮助您在 5 分钟内快速体验医疗设备生命周期知识图谱的核心功能。

## 前置要求

- Python 3.10+
- Neo4j 5.x（可选，CLI 命令可降级使用 CSV 数据）

## Step 1：安装依赖

```bash
cd equipment-lifecycle-kg
pip install -r requirements.txt
```

## Step 2：配置环境（可选）

如使用 Neo4j 图数据库，创建 `.env` 文件：

```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
API_PORT=8000
```

> **提示**：不配置 Neo4j 时，系统将自动降级使用 CSV 数据，CLI 所有功能仍可正常使用。

## Step 3：构建知识图谱（可选）

```bash
python kgctl.py build --data data/
```

成功输出示例：
```
INFO - 图谱构建成功
INFO - 节点总数: 68
INFO - 关系总数: 73
INFO - 耗时: 2.35s
```

## Step 4：体验核心功能

### 4.1 查询设备列表

```bash
# 查询所有设备
python kgctl.py query --all-equipment

# 按科室查询
python kgctl.py query --dept 内科
python kgctl.py query --dept 放射科
```

### 4.2 维保到期预警

```bash
# 90天内维保到期预警
python kgctl.py alert --days 90

# 查看已过期设备
python kgctl.py alert --overdue
```

### 4.3 自然语言查询

```bash
python kgctl.py nl --query "哪些设备90天内维保到期"
python kgctl.py nl --query "内科有哪些设备"
python kgctl.py nl --query "CT设备使用哪些耗材"
```

### 4.4 图谱统计

```bash
python kgctl.py stats
```

## Step 5：启动 Web 界面

### 启动 API 服务

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

### 启动 Streamlit 仪表盘（新窗口）

```bash
streamlit run src/web/app.py
```

访问 http://localhost:8501 查看可视化仪表盘。

## 下一步

- 查看 [README.md](README.md) 了解完整功能
- 查看 [API.md](API.md) 了解 REST API
- 查看 [data/README.md](data/README.md) 了解数据格式
- 查看 [FAQ.md](FAQ.md) 常见问题解答