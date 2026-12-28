"""Build fact_edit, dim_user, dim_page and dim_date from the clean edits.

How to run: docker compose exec spark /opt/spark/bin/spark-submit \
            --master 'local[4]' --driver-memory 1g batch/build_tables.py
Then run batch/check_tables.py to check the result.
"""
import config
from spark_tools import run_sql, start_spark

DIMENSIONS = ["dim_date", "dim_user", "dim_page"]


def save_dimension(spark, name):
    folder = f"{config.TABLES_FOLDER}/{name}"
    # One file is enough, because these tables are small.
    run_sql(spark, f"{name}.sql").coalesce(1).write.mode("overwrite").parquet(folder)
    print(f"Saved {folder}")


def save_fact(spark):
    folder = f"{config.TABLES_FOLDER}/fact_edit"
    # One folder per year, so a query about one year can skip all other years.
    run_sql(spark, "fact_edit.sql").write.mode("overwrite").partitionBy("year").parquet(folder)
    print(f"Saved {folder}")


def main():
    spark = start_spark("build_tables")
    spark.read.parquet(config.EDITS_FOLDER).createOrReplaceTempView("edits")
    for name in DIMENSIONS:
        save_dimension(spark, name)
    save_fact(spark)
    spark.stop()


if __name__ == "__main__":
    main()
