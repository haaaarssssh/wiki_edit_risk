"""Build fact_edit, dim_user, dim_page and dim_date from the clean edits, then check them.

How to run: docker compose exec spark /opt/spark/bin/spark-submit \
            --master 'local[4]' --driver-memory 1g batch/build_tables.py
"""
import sys

import config
from spark_tools import run_sql, start_spark

DIMENSIONS = ["dim_date", "dim_user", "dim_page"]


def save_dimension(spark, name):
    folder = f"{config.TABLES_FOLDER}/{name}"
    # One file is enough, because these tables are small.
    run_sql(spark, f"{name}.sql").coalesce(1).write.mode("overwrite").parquet(folder)


def save_fact(spark):
    folder = f"{config.TABLES_FOLDER}/fact_edit"
    # One folder per year, so a query about one year can skip all other years.
    run_sql(spark, "fact_edit.sql").write.mode("overwrite").partitionBy("year").parquet(folder)


def open_saved_table(spark, name):
    """Read the table back from disk, so the checks test what was really saved."""
    table = spark.read.parquet(f"{config.TABLES_FOLDER}/{name}")
    table.createOrReplaceTempView(name)
    print(f"{name}: {table.count():,} rows")


def check_tables(spark):
    failed_rules = 0
    for row in run_sql(spark, "check_tables.sql").collect():
        print(f"{row['rule']}: {row['bad_rows']:,}")
        if row["bad_rows"] != 0:
            failed_rules = failed_rules + 1
    if failed_rules > 0:
        sys.exit(f"Stopped: {failed_rules} checks failed.")
    print("All checks passed")


def main():
    spark = start_spark("build_tables")
    spark.read.parquet(config.EDITS_FOLDER).createOrReplaceTempView("edits")

    for name in DIMENSIONS:
        save_dimension(spark, name)
    save_fact(spark)

    for name in DIMENSIONS + ["fact_edit"]:
        open_saved_table(spark, name)
    check_tables(spark)
    spark.stop()


if __name__ == "__main__":
    main()
