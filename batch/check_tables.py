"""Check the saved tables. Stop with an error if any rule fails.

How to run: docker compose exec spark /opt/spark/bin/spark-submit \
            --master 'local[4]' --driver-memory 1g batch/check_tables.py
"""
import sys

import config
from spark_tools import run_sql, start_spark

TABLES = ["dim_date", "dim_user", "dim_page", "fact_edit"]


def open_tables(spark):
    """Read everything from disk, so the checks test what was really saved."""
    spark.read.parquet(config.EDITS_FOLDER).createOrReplaceTempView("edits")
    for name in TABLES:
        table = spark.read.parquet(f"{config.TABLES_FOLDER}/{name}")
        table.createOrReplaceTempView(name)
        print(f"{name}: {table.count():,} rows")


def count_failed_rules(spark):
    failed_rules = 0
    for row in run_sql(spark, "check_tables.sql").collect():
        print(f"{row['rule']}: {row['bad_rows']:,}")
        if row["bad_rows"] != 0:
            failed_rules = failed_rules + 1
    return failed_rules


def main():
    spark = start_spark("check_tables")
    open_tables(spark)
    failed_rules = count_failed_rules(spark)
    spark.stop()

    if failed_rules > 0:
        # An error exit code is how Airflow learns that this task failed.
        sys.exit(f"Stopped: {failed_rules} checks failed.")
    print("All checks passed")


if __name__ == "__main__":
    main()
