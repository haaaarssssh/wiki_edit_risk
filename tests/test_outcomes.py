"""Check how we find out what happened to an edit, and how we count the live results.

How to run: docker compose exec spark python3 -m pytest tests/test_outcomes.py
These tests never ask Wikipedia. They use made-up answers in a temporary folder.
"""
import datetime

import duckdb

import config
from streaming.check_outcomes import (
    check_due_edits, find_due_edits, read_outcomes, save_outcomes, utc_now,
)
from streaming.live_tables import measure_live_results, open_live_tables


def save_scored_edits(monkeypatch, tmp_path, edits):
    """Each edit is [revision_id, hours_ago, is_logged_out, is_risky]."""
    monkeypatch.setattr(config, "SCORED_FOLDER", str(tmp_path / "scored"))
    monkeypatch.setattr(config, "OUTCOMES_FOLDER", str(tmp_path / "outcomes"))
    folder = tmp_path / "scored" / "batch_id=0"
    folder.mkdir(parents=True)
    connection = duckdb.connect()
    connection.execute("""
        CREATE TABLE edits (revision_id BIGINT, edited_at TIMESTAMP,
                            is_logged_out BOOLEAN, is_risky BOOLEAN)
    """)
    for revision_id, hours_ago, is_logged_out, is_risky in edits:
        edited_at = utc_now() - datetime.timedelta(hours=hours_ago)
        row = [revision_id, edited_at, is_logged_out, is_risky]
        connection.execute("INSERT INTO edits VALUES (?, ?, ?, ?)", row)
    connection.execute(f"COPY edits TO '{folder}/edits.parquet' (FORMAT parquet)")


def test_checker_survives_a_fresh_install(monkeypatch, tmp_path):
    # Nothing has been scored yet, so the folder does not exist. This used to crash.
    monkeypatch.setattr(config, "SCORED_FOLDER", str(tmp_path / "scored"))
    check_due_edits()


def test_wikipedia_answer_becomes_outcomes():
    answer = {"pages": [{"revisions": [
        {"revid": 1, "tags": ["mw-reverted", "mobile edit"]},
        {"revid": 2, "tags": []},
    ]}]}
    outcomes = {}
    for revision_id, outcome, _ in read_outcomes([1, 2, 3], answer):
        outcomes[revision_id] = outcome
    # Wikipedia said nothing about edit 3, so its page was deleted.
    assert outcomes == {1: "reverted", 2: "kept", 3: "deleted"}


def test_edits_are_checked_once_and_not_before_48_hours(monkeypatch, tmp_path):
    save_scored_edits(monkeypatch, tmp_path, [
        [1, 47, False, False], [2, 49, False, False], [3, 50, False, False],
    ])
    assert find_due_edits(open_live_tables()) == [2, 3]

    save_outcomes(open_live_tables(), [[2, "kept", utc_now()]])
    assert find_due_edits(open_live_tables()) == [3]


def test_live_results_are_counted_correctly(monkeypatch, tmp_path):
    save_scored_edits(monkeypatch, tmp_path, [
        [1, 60, True, True], [2, 60, False, True], [3, 60, False, False], [4, 60, True, True],
    ])
    assert measure_live_results(open_live_tables()) == []

    now = utc_now()
    save_outcomes(open_live_tables(), [
        [1, "reverted", now], [2, "reverted", now], [3, "kept", now], [4, "deleted", now],
    ])
    results = {}
    for result in measure_live_results(open_live_tables()):
        results[result["name"]] = [result["precision"], result["recall"]]
    # The rule finds edit 1 but misses edit 2. The deleted edit 4 does not count.
    assert results == {"simple rule": [1.0, 0.5], "model": [1.0, 1.0]}
