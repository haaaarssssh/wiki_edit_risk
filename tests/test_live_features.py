"""Check that a live edit gets the same features as the same edit in the history dump.

How to run: docker compose exec spark python3 -m pytest tests/test_live_features.py
If the two differ, the model sees different data live than it saw in training.
"""
import json

from batch.spark_tools import run_sql, start_spark
from model.train import FEATURES


def get_features(spark):
    row = run_sql(spark, "model_features.sql").first()
    features = {}
    for name in FEATURES:
        features[name] = row[name]
    return features


def get_live_features(spark, user_name):
    event = {
        "meta": {"id": "abc", "dt": "2026-01-01T10:00:00Z"},
        "timestamp": 1767261600, "user": user_name, "title": "Cat", "namespace": 0,
        "bot": False, "minor": True,
        "length": {"old": 480, "new": 500}, "revision": {"new": 101},
    }
    # Kafka gives Spark a table with the message in a column called "value".
    messages = spark.createDataFrame([[json.dumps(event)]], ["value"])
    messages.createOrReplaceTempView("kafka_messages")
    run_sql(spark, "live_edits.sql").createOrReplaceTempView("live_edits")
    spark.sql("SELECT 'Ana' AS user_name, 4 AS edit_count").createOrReplaceTempView("known_users")
    run_sql(spark, "live_model_input.sql").createOrReplaceTempView("edits_for_model")
    return get_features(spark)


def get_history_features(spark, is_anonymous, is_temporary, past_edit_count):
    spark.sql(f"""
        SELECT 101 AS revision_id, 'train' AS split, FALSE AS is_reverted_48h,
               {is_anonymous} AS is_anonymous, {is_temporary} AS is_temporary,
               FALSE AS is_bot, TRUE AS is_minor, {past_edit_count} AS past_edit_count,
               0 AS page_namespace, 500 AS text_bytes, 20 AS bytes_changed
    """).createOrReplaceTempView("edits_for_model")
    return get_features(spark)


def test_known_user():
    spark = start_spark("tests")
    live = get_live_features(spark, "Ana")
    assert live == get_history_features(spark, "FALSE", "FALSE", 4)
    assert live["log_past_edits"] > 0


def test_unknown_user_has_zero_past_edits():
    spark = start_spark("tests")
    live = get_live_features(spark, "Somebody new")
    assert live == get_history_features(spark, "FALSE", "FALSE", 0)
    assert live["log_past_edits"] == 0


def test_people_who_are_not_logged_in():
    spark = start_spark("tests")
    ip_address = get_history_features(spark, "TRUE", "FALSE", 0)
    assert get_live_features(spark, "192.0.2.7") == ip_address
    assert get_live_features(spark, "2001:DB8::1") == ip_address

    # In the dump a temporary account can have past edits, but live we cannot know them.
    temporary_account = get_history_features(spark, "FALSE", "TRUE", 3)
    assert get_live_features(spark, "~2026-12345-67") == temporary_account
    assert temporary_account["is_logged_out"] == 1
