"""Check which events the producer sends, and that a crash cannot lose an edit.

How to run: docker compose exec spark python3 -m pytest tests/test_producer.py
These tests need no Kafka and no internet.
"""
import json

import pytest

import config
from streaming import producer

OUR_EDIT = {"wiki": config.WIKI, "type": "edit", "title": "Cat"}


def make_stream(event):
    """Return the lines that Wikimedia sends for one event."""
    return [b'id: position-1\n', b"data: " + json.dumps(event).encode("utf-8") + b"\n", b"\n"]


def test_only_edits_of_our_wiki_are_sent():
    assert producer.is_our_edit(OUR_EDIT)
    assert producer.is_our_edit({"wiki": config.WIKI, "type": "new"})
    assert not producer.is_our_edit({"wiki": "some_other_wiki", "type": "edit"})
    assert not producer.is_our_edit({"wiki": config.WIKI, "type": "log"})


def test_position_is_saved_after_the_edit_is_sent(monkeypatch):
    actions = []

    # These two replace the real functions, and only write down that they were called.
    def fake_send(kafka_producer, event):
        actions.append("sent " + event["title"])

    def fake_save(position):
        actions.append("saved " + position)

    monkeypatch.setattr(producer, "send_edit", fake_send)
    monkeypatch.setattr(producer, "save_position", fake_save)
    producer.forward_edits(make_stream(OUR_EDIT), None)
    assert actions == ["sent Cat", "saved position-1"]


def test_position_is_not_saved_when_sending_fails(monkeypatch):
    saved_positions = []

    def failing_send(kafka_producer, event):
        raise OSError("Kafka is down")

    monkeypatch.setattr(producer, "send_edit", failing_send)
    monkeypatch.setattr(producer, "save_position", saved_positions.append)
    with pytest.raises(OSError):
        producer.forward_edits(make_stream(OUR_EDIT), None)
    # If this position were saved, the edit would be skipped after a restart.
    assert saved_positions == []
