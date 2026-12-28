"""Small Spark helpers that more than one job needs.

How to use: from spark_tools import start_spark, run_sql
"""
import pathlib

from pyspark.sql import SparkSession

SQL_FOLDER = pathlib.Path("batch/sql")


def start_spark(job_name):
    builder = SparkSession.builder.appName(job_name)
    builder = builder.config("spark.sql.session.timeZone", "UTC")
    # Small pieces of 16 MB, so every core gets work and no piece needs much memory.
    builder = builder.config("spark.sql.files.maxPartitionBytes", "16m")
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    return spark


def run_sql(spark, file_name):
    query = (SQL_FOLDER / file_name).read_text()
    return spark.sql(query)
