"""Send live edits of our wiki from Wikimedia to Kafka. Runs until you stop it.

How to run: docker compose up -d producer
How to watch it: docker compose logs -f producer
"""
import http.client
import json
import time

from kafka import KafkaProducer
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.errors import TopicAlreadyExistsError

import config
from streaming.wikimedia_stream import load_position, open_stream, save_position

SECONDS_BETWEEN_SAVES = 10
SECONDS_BEFORE_RECONNECT = 5


def create_topic():
    admin = KafkaAdminClient(bootstrap_servers=config.KAFKA_SERVER)
    try:
        # One partition keeps all edits in order. One copy, because we have one broker.
        admin.create_topics([NewTopic(config.KAFKA_TOPIC, num_partitions=1, replication_factor=1)])
        print(f"Created topic {config.KAFKA_TOPIC}")
    except TopicAlreadyExistsError:
        print(f"Topic {config.KAFKA_TOPIC} already exists")
    admin.close()


def is_our_edit(event):
    # The stream has all wikis, and also log entries that are not edits.
    return event.get("wiki") == config.WIKI and event.get("type") in ["edit", "new"]


def send_edit(producer, event):
    message = json.dumps(event).encode("utf-8")
    # get() waits until Kafka has stored the edit. This is slow but safe, and our wiki
    # has only about one edit per minute.
    producer.send(config.KAFKA_TOPIC, message).get(timeout=30)
    print(f"{event['meta']['dt']} sent: {event['title']}")


def forward_edits(response, producer):
    """Read the stream line by line until the connection closes."""
    event_id = None
    last_save = 0  # so the first event saves a position at once
    for raw_line in response:
        line = raw_line.decode("utf-8").rstrip("\n")
        # Each event has an "id:" line first, and then a "data:" line.
        if line.startswith("id: "):
            event_id = line.removeprefix("id: ")
        elif line.startswith("data: "):
            event = json.loads(line.removeprefix("data: "))
            if is_our_edit(event):
                send_edit(producer, event)
            # Save only after sending. A crash may then send an edit twice, but never lose it.
            if event_id is not None and time.time() - last_save > SECONDS_BETWEEN_SAVES:
                save_position(event_id)
                last_save = time.time()


def main():
    create_topic()
    producer = KafkaProducer(bootstrap_servers=config.KAFKA_SERVER, acks="all")
    while True:
        try:
            position = load_position()
            print(f"Connecting to Wikimedia. Saved position found: {position is not None}")
            with open_stream(position) as response:
                forward_edits(response, producer)
            print("Wikimedia closed the connection. This is normal.")
        # OSError covers network errors and timeouts. HTTPException covers a cut-off answer.
        except (OSError, http.client.HTTPException) as error:
            print(f"Connection problem: {error}")
        time.sleep(SECONDS_BEFORE_RECONNECT)


if __name__ == "__main__":
    main()
