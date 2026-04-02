# Medical Equipment Lifecycle Knowledge Graph (Medical-Equipment-Lifecycle-KG)

A Neo4j-based knowledge graph for the complete lifecycle of medical equipment, supporting natural language queries for maintenance status, consumables traceability, and supplier management.

## Project Overview

This project reads equipment ledgers, maintenance records, consumables inventory, and supplier contract data to build a Neo4j property graph knowledge base. It enables clinical engineers to use natural language queries such as "Which equipment has maintenance expiring within 90 days?" and "Which consumables and suppliers does a certain equipment model use?", and automatically generates maintenance plan reminders.

**Core Features**:
- Batch load equipment, maintenance, consumables, and supplier data from CSV into Neo4j graph
- CLI batch queries (by department, model, maintenance status)
- Natural language query interface ("Which equipment has maintenance expiring within 90 days?")
- Maintenance expiration alerts and reminder lists
- Streamlit visualization dashboard
- FastAPI REST API

## Tech Stack

- **Graph Database**: Neo4j
- **Backend**: Python 3.10+, FastAPI, Click CLI
- **Frontend**: Streamlit + Pyvis
- **NLP**: sentence-transformers + FAISS
- **Data Processing**: pandas, pydantic

## Directory Structure

```
equipment-lifecycle-kg/
├── data/                    # Sample data CSVs
├── src/
│   ├── models/             # Data model definitions
│   ├── loaders/            # CSV data loaders
│   ├── kg/                 # Neo4j knowledge graph operations
│   ├── pipelines/          # Construction pipelines
│   ├── cli/                # CLI commands
│   │   └── commands/       # CLI subcommands
│   ├── nlp/                # Natural language processing
│   ├── alerts/             # Maintenance alerts
│   ├── api/                # FastAPI interfaces
│   ├── web/                # Streamlit frontend
│   │   └── pages/         # Web pages
│   └── visualization/       # Graph visualization
├── logs/                   # Log directory
├── tests/                  # Unit tests
├── requirements.txt
├── pyproject.toml
├── kgctl.py                # CLI entry script
├── QUICKSTART.md           # 5-minute quick start guide
├── FAQ.md                  # Frequently asked questions
├── ARCHITECTURE.md         # System architecture
├── API.md                  # API documentation
└── README.md
```

## Documentation

| Document | Description |
|------|------|
| [QUICKSTART.md](QUICKSTART.md) | 5-minute quick start guide |
| [FAQ.md](FAQ.md) | Frequently asked questions |
| [ARCHITECTURE.md](ARCHITECTURE.md) | System architecture and module descriptions |
| [API.md](API.md) | REST API detailed interface documentation |
| [data/README.md](data/README.md) | Data file format description |

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Neo4j Connection (Optional)

The system supports two running modes:
- **Neo4j Mode**: Uses graph database, supports full functionality (recommended)
- **CSV Fallback Mode**: Does not use Neo4j, functionality slightly limited

If using Neo4j, create a `.env` file:

```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
API_PORT=8000
```

### 3. Build Knowledge Graph (Required for Neo4j Mode)

```bash
# Using kgctl entry script
python kgctl.py build --data data/

# Or using module approach
python -m equipment_lifecycle_kg build --data data/
```

### 4. CLI Commands

```bash
# === Build Graph ===
python kgctl.py build --data data/              # Build graph from CSV
python kgctl.py build --data data/ --no-clear   # Incremental build

# === Query Commands ===
python kgctl.py query --all-equipment            # Query all equipment
python kgctl.py query --dept 内科                # Query by department
python kgctl.py query --equipment-id EQ001       # Query equipment details by ID
python kgctl.py query --equipment-model CT-2020  # Query consumables by model

# === Maintenance Alerts ===
python kgctl.py alert --days 90                  # Alert for equipment expiring within 90 days
python kgctl.py alert --overdue                   # Expired equipment
python kgctl.py alert --all                       # Show all statuses

# === Natural Language Queries ===
python kgctl.py nl --query "哪些设备90天内维保到期"
python kgctl.py nl --query "内科有哪些设备"
python kgctl.py nl --query "CT设备使用哪些耗材"

# === Statistics ===
python kgctl.py stats

# === Reset Graph ===
python kgctl.py reset

# === Output Format ===
python kgctl.py --output-format json query --all-equipment  # JSON format output
```

### 5. Start Web Interface

```bash
# FastAPI service (API port 8000)
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Streamlit dashboard (Web port 8501)
streamlit run src/web/app.py
```

Access:
- API documentation: http://localhost:8000/docs (Swagger UI)
- Web dashboard: http://localhost:8501

## Data Description

| File | Description |
|------|------|
| equipment_ledger.csv | Equipment ledger |
| maintenance_records.csv | Maintenance records |
| consumables.csv | Consumables inventory |
| supplier_contracts.csv | Supplier contracts |
| departments.csv | Department information |

See [data/README.md](data/README.md) for details.

## Use Cases

- **Clinical Engineers**: Quickly query equipment maintenance status, generate reminder lists
- **Equipment Department**: Consumables traceability, supplier management
- **IT Department**: Integration platform knowledge graph construction
- **Management**: Equipment asset statistics and forecasting

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
