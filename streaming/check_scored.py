"""Compare Kafka with the scored edits, to prove that nothing is lost or repeated.

How to run: docker compose exec producer python3 streaming/check_scored.py
"""
import json
import sys
import time

import duckdb
from kafka import KafkaConsumer

import config
from streaming.live_tables import has_scored_edits

# The scorer works every 30 seconds, so a very new edit may still be waiting for its turn.
SECONDS_TO_WAIT = 120


def read_kafka_ids():
    """Return the number of messages, and the ids of edits that should be scored by now."""
    consumer = KafkaConsumer(
        config.KAFKA_TOPIC,
        bootstrap_servers=config.KAFKA_SERVER,
        auto_offset_reset="earliest",
        consumer_timeout_ms=5000,  # stop when no message comes for 5 seconds
    )
    newest_allowed = (time.time() - SECONDS_TO_WAIT) * 1000
    message_count = 0
    event_ids = set()  # a set keeps each id only once
    for message in consumer:
        if message.timestamp <= newest_allowed:
            message_count = message_count + 1
            event_ids.add(json.loads(message.value)["meta"]["id"])
    return message_count, event_ids


def read_scored_ids():
    path = f"{config.SCORED_FOLDER}/*/*.parquet"
    rows = duckdb.sql(f"SELECT event_id FROM read_parquet('{path}')").fetchall()
    event_ids = []
    for row in rows:
        event_ids.append(row[0])
    return event_ids


def main():
    if not has_scored_edits():
        sys.exit("No scored edits yet. Wait a few minutes and try again.")
    message_count, kafka_ids = read_kafka_ids()
    scored_ids = read_scored_ids()
    lost = len(kafka_ids - set(scored_ids))
    repeated = len(scored_ids) - len(set(scored_ids))

    print(f"Messages in Kafka: {message_count} (older than {SECONDS_TO_WAIT} seconds)")
    print(f"Different edits in Kafka: {len(kafka_ids)}")
    print(f"Scored edits: {len(scored_ids)}")
    print(f"Lost edits: {lost}")
    print(f"Repeated edits: {repeated}")
    if lost > 0 or repeated > 0:
        sys.exit("Stopped: some edits were lost or repeated.")


if __name__ == "__main__":
    main()
