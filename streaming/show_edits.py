"""Print the edits stored in Kafka, from the oldest to the newest. Press Ctrl+C to stop.

How to run: docker compose exec producer python3 streaming/show_edits.py
"""
import json

from kafka import KafkaConsumer

import config


def main():
    # "earliest" starts at the oldest edit. Reading does not delete anything from Kafka.
    consumer = KafkaConsumer(
        config.KAFKA_TOPIC,
        bootstrap_servers=config.KAFKA_SERVER,
        auto_offset_reset="earliest",
    )
    for message in consumer:
        event = json.loads(message.value)
        print(f"offset {message.offset}: {event['meta']['dt']} | {event['title']}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped")
