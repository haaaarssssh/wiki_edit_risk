"""Open the scored edits and their outcomes in DuckDB, and measure the live results.

How to use: from streaming.live_tables import open_live_tables, measure_live_results
"""
import datetime
import pathlib

import duckdb

import config
from model.metrics import calculate_metrics


def has_scored_edits():
    """DuckDB stops with an error when there are no files to read, so ask this first."""
    scored_files = list(pathlib.Path(config.SCORED_FOLDER).glob("*/*.parquet"))
    return len(scored_files) > 0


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


def first_check_time(connection):
    first_edit = connection.sql("SELECT MIN(edited_at) FROM scored").fetchone()[0]
    return first_edit + datetime.timedelta(hours=config.HOURS_BEFORE_CHECK)


def measure_live_results(connection):
    """Return one row for the simple rule and one for the model. Empty if nothing is checked."""
    query = pathlib.Path("streaming/live_outcomes.sql").read_text()
    results = []
    for row in connection.sql(query).fetchall():
        name, correct_flags, false_alarms, missed_reverts, correct_passes = row
        metrics = calculate_metrics(correct_flags, false_alarms, missed_reverts, correct_passes)
        results.append({
            "name": name,
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "correct_flags": correct_flags,
            "false_alarms": false_alarms,
            "missed_reverts": missed_reverts,
            "correct_passes": correct_passes,
        })
    return results
