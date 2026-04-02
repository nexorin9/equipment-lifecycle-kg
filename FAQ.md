# 常见问题解答（FAQ）

## 安装与配置

### Q1：安装依赖时出现版本冲突怎么办？

**A**：建议使用 Python 3.10 或 3.11。执行以下命令安装依赖：

```bash
pip install -r requirements.txt --no-deps  # 先安装无依赖的包
pip install -r requirements.txt             # 再完整安装
```

如仍有问题，可逐个安装核心依赖：

```bash
pip install neo4j pandas click fastapi streamlit pyvis sentence-transformers faiss-cpu pydantic python-dotenv
```

### Q2：Neo4j 连接失败如何处理？

**A**：请按以下顺序排查：

1. **确认 Neo4j 服务已启动**
   ```bash
   # macOS/Linux
   neo4j start

   # Windows（使用 Neo4j Desktop 或服务）
   ```

2. **检查连接参数**
   ```bash
   # 测试连接
   python -c "from src.kg.health import health_check; print(health_check())"
   ```

3. **确认 .env 文件配置正确**
   ```env
   NEO4J_URI=bolt://localhost:7687
   NEO4J_USER=neo4j
   NEO4J_PASSWORD=your_password
   ```

4. **降级使用 CSV 模式**
   ```bash   # CLI 命令在无 Neo4j 时会自动降级到 CSV 数据源
   python kgctl.py query --dept 内科
   ```

### Q3：Python 模块导入报错 "ModuleNotFoundError"

**A**：请确保在项目根目录运行，或将项目根目录加入 PYTHONPATH：

```bash
# 方法1：在项目根目录运行
cd equipment-lifecycle-kg
python kgctl.py --help

# 方法2：设置 PYTHONPATH
export PYTHONPATH=/path/to/equipment-lifecycle-kg:$PYTHONPATH
python kgctl.py --help
```

## 数据相关

### Q4：如何准备自己的设备数据？

**A**：请参考 [data/README.md](data/README.md)，其中详细说明了：

- 各 CSV 文件的字段格式
- 字段取值规范
- 数据质量检查清单
- 数据加载顺序

关键步骤：

1. 导出设备台账（设备编号、名称、型号、购置日期、维保到期日等）
2. 整理维保记录（设备编号、维修类型、维修日期、维修商等）
3. 建立设备型号与耗材的对应关系
4. 确保科室名称在设备台账和科室表中一致

### Q5：设备型号与耗材的对应关系如何建立？

**A**：在 `consumables.csv` 中，「对应设备型号」字段须与 `equipment_ledger.csv` 中的「型号」字段**精确匹配**（含空格、大小写）。

示例：
```
# equipment_ledger.csv
设备编号,名称,型号,...
EQ001,数字化X光机,Philips DigitalDiagnost C,...

# consumables.csv
耗材编号,耗材名称,对应设备型号,...
CON001,DR平板探测器,Philips DigitalDiagnost C,...
```

### Q6：数据加载失败或关系没有建立？

**A**：请按以下顺序排查：

1. **检查 CSV 编码**：确保使用 UTF-8 编码（推荐带 BOM）
   ```bash
   file -i your_file.csv   # Linux/Mac
   # Windows 下用记事本另存为选择 UTF-8 with BOM
   ```

2. **检查字段名称**：CSV 表头须与 data/README.md 中完全一致

3. **检查数据一致性**：
   - 维保记录中的「设备编号」须在设备台账中存在
   - 设备台账中的「科室」须在科室表中存在
   - 耗材中的「供应商编号」须能对应到供应商

4. **查看构建日志**：重新构建时注意控制台输出的错误信息
   ```bash
   python kgctl.py build --data data/ 2>&1 | tee build.log
   ```

## CLI 命令

### Q7：kgctl.py 和 python -m equipment_lifecycle_kg 有什么区别？

**A**：两者功能完全一致，都调用同一个 CLI 框架：

```bash
# 方式1：直接运行入口脚本
python kgctl.py build --data data/

# 方式2：作为模块运行
python -m equipment_lifecycle_kg build --data data/

# Windows PowerShell
python kgctl.py build --data data/
```

### Q8：如何查看所有可用命令？

**A**：使用 `--help` 选项：

```bash
# 查看所有子命令
python kgctl.py --help

# 查看特定子命令帮助
python kgctl.py build --help
python kgctl.py query --help
python kgctl.py alert --help
python kgctl.py nl --help
```

### Q9：查询结果太多，如何限制数量？

**A**：在 API 端可通过 `limit` 参数限制；在 CLI 中结果默认以表格形式展示，可配合管道使用：

```bash
# 配合 head 限制行数
python kgctl.py query --all-equipment | head -20

# 输出为 JSON 便于程序处理
python kgctl.py query --all-equipment --output-format json
```

## Web 服务

### Q10：Streamlit 页面空白或不显示内容？

**A**：请按以下顺序排查：

1. **确认 API 服务已启动**
   ```bash
   uvicorn src.api.main:app --host 0.0.0.0 --port 8000
   ```

2. **检查 API 是否正常响应**
   ```bash
   curl http://localhost:8000/health
   ```

3. **清除浏览器缓存**，或尝试无痕模式

4. **检查 Streamlit 日志**中的错误信息

### Q11：如何自定义 API 服务端口？

**A**：有两种方式：

1. **通过 .env 文件**
   ```env
   API_PORT=9000
   ```

2. **直接指定**
   ```bash
   uvicorn src.api.main:app --host 0.0.0.0 --port 9000
   ```

## 性能与扩展

### Q12：数据量很大时构建很慢怎么办？

**A**：可采用以下优化策略：

1. **使用 Neo4j 批量导入**
   ```bash
   # Neo4j 提供了 apoc.import.csv 等批量导入工具
   # 参见 Neo4j 官方文档
   ```

2. **减少关系创建**
   ```bash
   # 增量构建，不清空现有图谱
   python kgctl.py build --no-clear
   ```

3. **优化 CSV 文件**
   ```bash
   # 预先排序数据，减少索引重建
   sort equipment_ledger.csv -o equipment_ledger.csv
   ```

### Q13：能否不使用 Neo4j？

**A**：可以。系统设计了**降级机制**：

- CLI 命令优先使用 Neo4j，如连接失败自动降级到 CSV 数据源
- API 服务同样支持 CSV 降级
- Streamlit 前端通过 API 与后端通信，不直接依赖 Neo4j

降级后的功能限制：
- 无法使用多跳查询
- 无法使用图谱可视化
- 自然语言查询降级为基于关键词的规则匹配

## 其他

### Q14：如何查看版本信息？

**A**：

```bash
python kgctl.py --version 2>&1 || python kgctl.py --help
```

### Q15：项目如何贡献代码或反馈问题？

**A**：欢迎提交 Issue 或 Pull Request。主要开发分支：

- `main`：稳定版本
- `dev`：开发版本

提交前请确保：
- 代码符合 PEP 8 规范
- 新功能有单元测试
- 运行 `pytest tests/` 通过