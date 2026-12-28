"""Run every .sql file in this folder with DuckDB and print the answers.

How to run: docker compose exec spark python3 analysis/run_queries.py
"""
import pathlib
import time

import duckdb

import config


def open_tables():
    connection = duckdb.connect()
    # Limits that fit the container. DuckDB uses the temp folder when memory is full.
    connection.execute("SET memory_limit = '1GB'")
    connection.execute("SET threads = 4")
    connection.execute("SET temp_directory = '/tmp/duckdb'")

    # A view only stores the path. The data stays in the Parquet files.
    for name in ["dim_date", "dim_user", "dim_page"]:
        path = f"{config.TABLES_FOLDER}/{name}/*.parquet"
        connection.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{path}')")

    # The year is only in the folder names (year=2024), so DuckDB must read it from there.
    path = f"{config.TABLES_FOLDER}/fact_edit/*/*.parquet"
    connection.execute(
        f"CREATE VIEW fact_edit AS SELECT * FROM read_parquet('{path}', hive_partitioning = true)"
    )
    return connection


def main():
    connection = open_tables()
    for query_file in sorted(pathlib.Path("analysis").glob("*.sql")):
        start = time.time()
        result = connection.sql(query_file.read_text())
        print(f"\n=== {query_file.name}")
        result.show(max_rows=50)
        print(f"{time.time() - start:.1f} seconds")


if __name__ == "__main__":
    main()
