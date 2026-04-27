"""
crypto_pipeline_dag.py - Apache Airflow DAG
=============================================
Orchestrates the crypto data pipeline on an hourly schedule.

DAG: initialize_db >> fetch_data >> transform_data >> store_data
"""

import os, sys, json
from datetime import timedelta
from pathlib import Path
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

default_args = {
    "owner": "data_engineering",
    "depends_on_past": False,
    "email_on_failure": True,
    "email": [os.getenv("ALERT_EMAIL", "admin@example.com")],
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "execution_timeout": timedelta(minutes=10),
}

def task_initialize_db(**kwargs):
    from scripts.store_data import initialize_database
    initialize_database()

def task_fetch_data(**kwargs):
    from scripts.fetch_data import fetch_crypto_data
    raw_data = fetch_crypto_data()
    kwargs["ti"].xcom_push(key="raw_crypto_data", value=json.dumps(raw_data))

def task_transform_data(**kwargs):
    from scripts.transform_data import transform_crypto_data
    ti = kwargs["ti"]
    raw_data = json.loads(ti.xcom_pull(task_ids="fetch_data", key="raw_crypto_data"))
    df = transform_crypto_data(raw_data)
    ti.xcom_push(key="transformed_data", value=df.to_json(orient="records"))

def task_store_data(**kwargs):
    import pandas as pd
    from scripts.store_data import store_dataframe
    ti = kwargs["ti"]
    df = pd.read_json(ti.xcom_pull(task_ids="transform_data", key="transformed_data"), orient="records")
    store_dataframe(df)

with DAG(
    dag_id="crypto_data_pipeline",
    default_args=default_args,
    description="Hourly crypto price pipeline: CoinGecko → SQLite",
    schedule_interval=os.getenv("DAG_SCHEDULE", "@hourly"),
    start_date=days_ago(1),
    catchup=False,
    max_active_runs=1,
    tags=["crypto", "data-engineering", "pipeline"],
) as dag:
    t1 = PythonOperator(task_id="initialize_db", python_callable=task_initialize_db)
    t2 = PythonOperator(task_id="fetch_data", python_callable=task_fetch_data)
    t3 = PythonOperator(task_id="transform_data", python_callable=task_transform_data)
    t4 = PythonOperator(task_id="store_data", python_callable=task_store_data)
    t1 >> t2 >> t3 >> t4
