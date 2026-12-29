"""Open the scored edits and their outcomes in DuckDB.

How to use: from streaming.live_tables import open_live_tables
"""
import pathlib

import duckdb

import config


def open_live_tables():
    connection = duckdb.connect()
    # Our times are in UTC, so DuckDB must use UTC too.
    connection.execute("SET TimeZone = 'UTC'")
    connection.execute(
        f"CREATE VIEW scored AS SELECT * FROM read_parquet('{config.SCORED_FOLDER}/*/*.parquet')"
    )
    outcome_files = list(pathlib.Path(config.OUTCOMES_FOLDER).glob("*.parquet"))
    if len(outcome_files) > 0:
        source = f"SELECT * FROM read_parquet('{config.OUTCOMES_FOLDER}/*.parquet')"
        connection.execute(f"CREATE VIEW outcomes AS {source}")
    else:
        # Before the first check there are no files, so start with an empty table.
        connection.execute(
            "CREATE TABLE outcomes (revision_id BIGINT, outcome VARCHAR, checked_at TIMESTAMP)"
        )
    return connection
