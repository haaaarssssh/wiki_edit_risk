"""Run the real load and table jobs on a very small dump, and check the result.

How to run: docker compose exec spark python3 -m pytest tests/test_pipeline.py
"""
import duckdb
import pytest

import build_tables
import check_tables
import config
import load_history
from tests.small_history import make_line, save_dump

ONE_HOUR = 60 * 60


def use_temporary_folders(monkeypatch, tmp_path):
    # Without this, the tests would replace the real tables with four made-up edits.
    # pytest puts the real settings back after each test.
    monkeypatch.setattr(config, "RAW_FOLDER", str(tmp_path / "raw"))
    monkeypatch.setattr(config, "EDITS_FOLDER", str(tmp_path / "edits"))
    monkeypatch.setattr(config, "TABLES_FOLDER", str(tmp_path / "tables"))


def make_test_lines():
    reverted_fast = {"revision_is_identity_reverted": "true",
                     "revision_seconds_to_identity_revert": str(1 * ONE_HOUR)}
    reverted_late = {"revision_id": "102", "event_user_revision_count": "6",
                     "revision_is_identity_reverted": "true",
                     "revision_seconds_to_identity_revert": str(49 * ONE_HOUR)}
    logged_out = {"revision_id": "103", "event_user_id": "", "page_id": "",
                  "event_user_is_anonymous": "true", "event_user_revision_count": ""}
    not_an_edit = {"event_entity": "page", "revision_id": ""}
    return [make_line(reverted_fast), make_line(reverted_late),
            make_line(logged_out), make_line(not_an_edit)]


def read_fact_table():
    query = f"""
        SELECT revision_id, user_id, page_id, past_edit_count, is_reverted_48h
        FROM read_parquet('{config.TABLES_FOLDER}/fact_edit/*/*.parquet')
        ORDER BY revision_id
    """
    return duckdb.sql(query).fetchall()


def test_dump_becomes_correct_tables(monkeypatch, tmp_path):
    use_temporary_folders(monkeypatch, tmp_path)
    save_dump(tmp_path / "raw", make_test_lines())

    # Two runs must give the same rows as one run.
    for _ in range(2):
        load_history.main()
        build_tables.main()
    check_tables.main()

    assert read_fact_table() == [
        (101, 10, 1, 4, True),     # the dump counts this edit too, so 5 becomes 4
        (102, 10, 1, 5, False),    # reverted, but after more than 48 hours
        (103, -1, -1, 0, False),   # unknown user and page
    ]


def test_wrong_number_of_columns_stops_the_job(monkeypatch, tmp_path):
    use_temporary_folders(monkeypatch, tmp_path)
    save_dump(tmp_path / "raw", [make_line({}), make_line({}) + "\tone value too many"])

    with pytest.raises(SystemExit, match="every line must have 78 columns"):
        load_history.main()
    assert not (tmp_path / "edits").exists()
