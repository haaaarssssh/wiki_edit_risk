"""Time the same query with two kinds of join, and save the EXPLAIN plans.

How to run: docker compose exec spark /opt/spark/bin/spark-submit \
            --master 'local[4]' --driver-memory 1g tuning/compare_joins.py
"""
import contextlib
import pathlib
import statistics
import sys
import time

import config
from batch.spark_tools import start_spark

FOLDER = pathlib.Path("tuning")
TIMED_RUNS = 5


def run_query(spark, name):
    """Run one query. Return its rows, its time in seconds, and the query itself."""
    query = spark.sql((FOLDER / f"{name}.sql").read_text())
    start = time.time()
    rows = query.collect()
    return rows, time.time() - start, query


def save_plan(name, query):
    """Save the plan after the query ran, because Spark can change a plan while running."""
    with open(FOLDER / f"{name}_plan.txt", "w") as plan_file:
        # explain() can only print, so send what it prints to the file.
        with contextlib.redirect_stdout(plan_file):
            query.explain("formatted")


def main():
    spark = start_spark("compare_joins")
    for table in ["fact_edit", "dim_page"]:
        spark.read.parquet(f"{config.TABLES_FOLDER}/{table}").createOrReplaceTempView(table)

    # The first run of anything in Spark is slow, so run each query once without counting it.
    before_rows, _, before_query = run_query(spark, "before")
    after_rows, _, after_query = run_query(spark, "after")
    save_plan("before", before_query)
    save_plan("after", after_query)
    if before_rows != after_rows:
        sys.exit("Stopped: the two queries gave different answers.")
    print("Both queries gave the same answer:")
    after_query.show(5)

    before_times = []
    after_times = []
    for run_number in range(1, TIMED_RUNS + 1):
        # Take turns, so a slow moment on the computer does not hurt only one of them.
        before_seconds = run_query(spark, "before")[1]
        after_seconds = run_query(spark, "after")[1]
        before_times.append(before_seconds)
        after_times.append(after_seconds)
        print(f"Run {run_number}: before {before_seconds:.2f} s, after {after_seconds:.2f} s")

    # The median is the middle value, so one unusual run does not change it much.
    before_median = statistics.median(before_times)
    after_median = statistics.median(after_times)
    print(f"Median before: {before_median:.2f} s")
    print(f"Median after: {after_median:.2f} s")
    print(f"Before / after: {before_median / after_median:.2f}")
    spark.stop()


if __name__ == "__main__":
    main()
