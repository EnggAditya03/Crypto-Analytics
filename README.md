# 📊 Automated Crypto Data Pipeline & Dashboard

A **production-ready** data engineering project that fetches real-time cryptocurrency data, processes it through an automated pipeline, stores it in a database, and visualizes it in an interactive dashboard.

Built for learning, portfolio showcasing, and data engineering interviews.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Airflow](https://img.shields.io/badge/Apache_Airflow-2.8+-017CEE?logo=apacheairflow&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐     ┌──────────────┐
│   CoinGecko     │────▶│  Data Ingestion  │────▶│ Transformation  │────▶│   SQLite DB  │
│   Public API    │     │  (fetch_data.py) │     │(transform_data) │     │ (store_data) │
└─────────────────┘     └──────────────────┘     └─────────────────┘     └──────┬───────┘
                                                                                │
                        ┌──────────────────┐                                    │
                        │  Apache Airflow  │◀───── Orchestrates hourly ─────────┤
                        │  (DAG Schedule)  │                                    │
                        └──────────────────┘                                    │
                                                                                ▼
                                                                   ┌──────────────────┐
                                                                   │    Streamlit      │
                                                                   │    Dashboard      │
                                                                   └──────────────────┘
```

---

## 📁 Project Structure

```
crypto-data-pipeline/
├── scripts/                    # Core pipeline modules
│   ├── __init__.py
│   ├── config.py              # Centralized configuration & env vars
│   ├── fetch_data.py          # API data ingestion with retries
│   ├── transform_data.py      # Data cleaning & metric calculation
│   ├── store_data.py          # SQLite storage operations
│   └── pipeline.py            # End-to-end orchestrator
├── dags/                       # Airflow DAGs
│   └── crypto_pipeline_dag.py # Hourly scheduled pipeline DAG
├── dashboard/                  # Visualization layer
│   └── app.py                 # Streamlit interactive dashboard
├── db/                         # SQLite database (auto-created)
├── logs/                       # Pipeline log files (auto-created)
├── .env.example               # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **Real-Time Data** | Fetches live prices from CoinGecko API (BTC, ETH, SOL, etc.) |
| **Auto Retries** | Exponential back-off on API failures with configurable retry count |
| **Data Transformation** | Cleans JSON, calculates % changes, adds volatility metrics |
| **Historical Storage** | SQLite with append mode — preserves all historical snapshots |
| **Airflow DAG** | Production-grade DAG with XCom, retries, and modular tasks |
| **Interactive Dashboard** | Streamlit app with price trends, comparisons, and volume charts |
| **Logging** | Structured file + console logging with configurable levels |
| **Environment Configs** | All settings via `.env` file — no hardcoded values |

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- pip (Python package manager)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/crypto-data-pipeline.git
cd crypto-data-pipeline
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment (Optional)

```bash
cp .env.example .env
# Edit .env to customize coins, schedule, etc.
```

### 5. Run the Pipeline

```bash
# Execute the full pipeline once
python -m scripts.pipeline
```

### 6. Launch the Dashboard

```bash
streamlit run dashboard/app.py
```

The dashboard will open at `http://localhost:8501`.

---

## ⚙️ Airflow Setup

### Install Airflow

```bash
pip install apache-airflow==2.8.0 --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.8.0/constraints-3.10.txt"
```

### Configure & Start

```bash
# Initialize the database
airflow db init

# Create an admin user
airflow users create --role Admin --username admin --password admin --email admin@example.com --firstname Admin --lastname User

# Copy the DAG file
cp dags/crypto_pipeline_dag.py ~/airflow/dags/

# Start the services
airflow webserver --port 8080 &
airflow scheduler &
```

Access the Airflow UI at `http://localhost:8080`.

---

## 📊 Dashboard Screenshots

> **Price Trends** — Track cryptocurrency prices over time with interactive line charts.

`[Screenshot: Price trends chart]`

> **Coin Comparison** — Compare market caps and trading volumes side by side.

`[Screenshot: Market cap comparison]`

> **24h Change Analysis** — See which coins gained or lost in the last 24 hours.

`[Screenshot: Percentage change bars]`

---

## 🔧 Configuration

All settings are managed via environment variables (`.env` file):

| Variable | Default | Description |
|----------|---------|-------------|
| `COINGECKO_API_URL` | `https://api.coingecko.com/api/v3` | API base URL |
| `CRYPTO_COINS` | `bitcoin,ethereum,solana,...` | Coins to track |
| `CURRENCY` | `usd` | Target fiat currency |
| `DB_PATH` | `./db/crypto_data.db` | Database file path |
| `API_RETRY_COUNT` | `3` | Max retry attempts |
| `API_RETRY_DELAY` | `5` | Base delay between retries (sec) |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `DAG_SCHEDULE` | `@hourly` | Airflow schedule interval |

---

## 🧪 Testing Individual Components

```bash
# Test data fetching
python -c "from scripts.fetch_data import fetch_crypto_data; print(fetch_crypto_data())"

# Test transformation
python -c "from scripts.transform_data import transform_crypto_data; print(transform_crypto_data.__doc__)"

# Test database
python -c "from scripts.store_data import initialize_database; initialize_database(); print('DB ready')"

# Run full pipeline
python -m scripts.pipeline
```

---

## 🗄️ Database Schema

```sql
CREATE TABLE crypto_prices (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    coin_id              TEXT    NOT NULL,
    symbol               TEXT    NOT NULL,
    name                 TEXT    NOT NULL,
    price_usd            REAL    NOT NULL,
    market_cap           REAL,
    total_volume         REAL,
    pct_change_1h        REAL    DEFAULT 0.0,
    pct_change_24h       REAL    DEFAULT 0.0,
    pct_change_7d        REAL    DEFAULT 0.0,
    market_cap_rank      INTEGER,
    volatility_indicator REAL    DEFAULT 0.0,
    timestamp            TEXT    NOT NULL
);
```

---

## 📝 Key Design Decisions

1. **SQLite over PostgreSQL** — Zero-config, portable, perfect for portfolio projects
2. **Streamlit over Power BI** — Free, Python-native, easy to deploy
3. **XCom for Airflow tasks** — Keeps tasks decoupled while sharing data
4. **Append-only storage** — Preserves complete price history for trend analysis
5. **Environment variables** — Production pattern, no secrets in code

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License.

---

## 🙏 Acknowledgments

- [CoinGecko](https://www.coingecko.com/) — Free cryptocurrency API
- [Apache Airflow](https://airflow.apache.org/) — Workflow orchestration
- [Streamlit](https://streamlit.io/) — Data app framework
- [Plotly](https://plotly.com/) — Interactive visualization library
