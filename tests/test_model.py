"""Check the metrics, the threshold choice and the rules against data leakage.

How to run: docker compose exec spark python3 -m pytest tests/test_model.py
"""
import pytest

import config
from batch.spark_tools import start_spark
from model.evaluate import choose_threshold
from model.metrics import calculate_metrics
from model.train import FEATURES, load_features


def test_metrics_match_a_calculation_by_hand():
    metrics = calculate_metrics(
        correct_flags=6, false_alarms=2, missed_reverts=4, correct_passes=88
    )
    assert metrics["precision"] == 0.75               # 6 of 8 flags were right
    assert metrics["recall"] == 0.6                   # 6 of 10 reverts were found
    assert metrics["f1"] == pytest.approx(2 / 3)      # approx, because of tiny rounding errors
    assert metrics["accuracy"] == 0.94


def test_a_model_that_flags_nothing_gets_zero_and_no_error():
    metrics = calculate_metrics(
        correct_flags=0, false_alarms=0, missed_reverts=10, correct_passes=90
    )
    assert metrics["precision"] == 0
    assert metrics["recall"] == 0
    # This is why we never judge by accuracy alone.
    assert metrics["accuracy"] == 0.9


def test_threshold_with_the_best_f1_wins():
    assert choose_threshold({0.1: {"f1": 0.2}, 0.2: {"f1": 0.5}, 0.3: {"f1": 0.4}}) == 0.2


def test_facts_from_the_future_are_not_features():
    for name in ["is_reverted", "is_reverted_48h", "seconds_to_revert",
                 "is_page_deleted_later", "label"]:
        assert name not in FEATURES


def test_split_by_time_and_leave_out_the_last_48_hours(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "TABLES_FOLDER", str(tmp_path))
    spark = start_spark("tests")
    # Only edited_at and revision_id matter here. The other columns are the same in every row.
    spark.sql("""
        SELECT revision_id, CAST(edited_at AS TIMESTAMP) AS edited_at,
               FALSE AS is_anonymous, FALSE AS is_temporary, FALSE AS is_bot,
               FALSE AS is_minor, 0 AS page_namespace, 5 AS past_edit_count,
               500 AS text_bytes, 20 AS bytes_changed, FALSE AS is_reverted_48h
        FROM VALUES (1, '2021-12-31 23:59:59'), (2, '2022-01-01 00:00:00'),
                    (3, '2025-07-01 00:00:00'), (4, '2026-01-01 00:00:00'),
                    (5, '2026-03-08 13:00:00'), (6, '2026-03-10 12:00:00')
             AS edits (revision_id, edited_at)
    """).write.parquet(f"{tmp_path}/fact_edit")

    splits = {}
    for row in load_features(spark).collect():
        splits[row["revision_id"]] = row["split"]
    # Edit 1 is too old. Edits 5 and 6 are less than 48 hours older than the newest edit.
    assert splits == {2: "train", 3: "validation", 4: "test"}
