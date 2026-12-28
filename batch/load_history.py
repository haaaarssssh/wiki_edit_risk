"""Turn the raw dump into clean Parquet files with one row per edit.

How to run: docker compose exec spark /opt/spark/bin/spark-submit \
            --master 'local[4]' --driver-memory 1g batch/load_history.py
"""
import pathlib
import sys

from pyspark.sql import SparkSession
from pyspark.sql import functions

import config
from columns import COLUMNS
from find_dump import find_newest_dump

SQL_FOLDER = pathlib.Path("batch/sql")


def start_spark():
    builder = SparkSession.builder.appName("load_history")
    builder = builder.config("spark.sql.session.timeZone", "UTC")
    # Small pieces of 16 MB, so every core gets work and no piece needs much memory.
    builder = builder.config("spark.sql.files.maxPartitionBytes", "16m")
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    return spark


def run_sql(spark, file_name):
    query = (SQL_FOLDER / file_name).read_text()
    return spark.sql(query)


def read_raw_lines(spark, dump_path):
    """Read each line and cut it at the tabs. The result is one list of texts per line."""
    # Without lineSep, Spark would also break lines at a carriage return inside a comment.
    lines = spark.read.option("lineSep", "\n").text(dump_path)
    print(f"Partitions: {lines.rdd.getNumPartitions()}")
    fields = functions.split(lines["value"], "\t").alias("fields")
    return lines.select(fields)


def check_column_count(spark):
    """Stop if any line has the wrong number of columns. Return the number of edits."""
    line_count = 0
    edit_count = 0
    has_wrong_lines = False
    for row in run_sql(spark, "count_raw_lines.sql").collect():
        print(f"Lines with {row['column_count']} columns: {row['line_count']:,}")
        line_count = line_count + row["line_count"]
        edit_count = edit_count + row["edit_count"]
        if row["column_count"] != len(COLUMNS):
            has_wrong_lines = True

    print(f"Lines read by Spark: {line_count:,}")
    if line_count == 0:
        sys.exit("The dump is empty.")
    if has_wrong_lines:
        # A shifted column would put wrong values under right names, so do not continue.
        sys.exit(f"Stopped: every line must have {len(COLUMNS)} columns.")
    return edit_count


def name_the_columns(raw_lines):
    """Give each position its name from columns.py, so the SQL can use names."""
    named_columns = []
    for position in range(len(COLUMNS)):
        named_columns.append(raw_lines["fields"][position].alias(COLUMNS[position]))
    return raw_lines.select(named_columns)


def check_saved_edits(spark, expected_edits):
    """Read the saved files again, because only the files on disk prove the job worked."""
    spark.read.parquet(config.EDITS_FOLDER).createOrReplaceTempView("edits")
    checks = run_sql(spark, "check_edits.sql").first()
    print(f"Edits in the raw dump: {expected_edits:,}")
    for name in checks.asDict():
        print(f"{name}: {checks[name]:,}")
    if checks["saved_edits"] != expected_edits:
        sys.exit("Stopped: saved edits do not match the edits in the raw dump.")
    run_sql(spark, "reverts_by_year.sql").show(50)


def main():
    spark = start_spark()
    dump_path = find_newest_dump()
    print(f"Reading {dump_path}")

    raw_lines = read_raw_lines(spark, dump_path)
    raw_lines.createOrReplaceTempView("raw_lines")
    edit_count = check_column_count(spark)

    name_the_columns(raw_lines).createOrReplaceTempView("raw_events")
    edits = run_sql(spark, "select_edits.sql")
    # "overwrite" replaces the old files, so running this twice does not double the rows.
    edits.write.mode("overwrite").partitionBy("year").parquet(config.EDITS_FOLDER)

    check_saved_edits(spark, edit_count)
    spark.stop()


if __name__ == "__main__":
    main()
