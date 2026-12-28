"""Airflow DAG: download -> load -> build tables -> quality checks.

How to run: open http://localhost:8081, switch the DAG on, and press Trigger.
Airflow finds this file by itself, because it is in the dags folder.
"""
import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

SPARK_SUBMIT = "/opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g"

dag = DAG(
    dag_id="wiki_edit_risk",
    # 06:00 UTC on day 6 of each month. The dump appears a few days after a month ends.
    schedule="0 6 6 * *",
    start_date=datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc),
    # Each dump holds the full history, so there is no reason to run for missed months.
    catchup=False,
    # Two runs at once would write to the same folders and damage them.
    max_active_runs=1,
)

download = BashOperator(
    task_id="download",
    bash_command="python3 batch/download.py",
    # Without cwd, Airflow starts in a temporary folder and cannot find batch/.
    cwd="/app",
    # Only this task uses the internet, so only this task can be fixed by trying again.
    retries=2,
    retry_delay=datetime.timedelta(minutes=5),
    dag=dag,
)

load_history = BashOperator(
    task_id="load_history",
    bash_command=f"{SPARK_SUBMIT} batch/load_history.py",
    cwd="/app",
    dag=dag,
)

build_tables = BashOperator(
    task_id="build_tables",
    bash_command=f"{SPARK_SUBMIT} batch/build_tables.py",
    cwd="/app",
    dag=dag,
)

check_tables = BashOperator(
    task_id="check_tables",
    bash_command=f"{SPARK_SUBMIT} batch/check_tables.py",
    cwd="/app",
    dag=dag,
)

# ">>" means "then". A task starts only if the task before it worked.
download >> load_history >> build_tables >> check_tables
