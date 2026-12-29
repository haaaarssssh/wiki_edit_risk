"""Open the Wikimedia live stream, and remember how far we have read.

How to use: from streaming.wikimedia_stream import open_stream, load_position, save_position
"""
import pathlib
import urllib.request

import config

POSITION_FILE = pathlib.Path(config.LIVE_FOLDER) / "last_event_id.txt"


def load_position():
    if POSITION_FILE.exists():
        return POSITION_FILE.read_text()
    return None


def save_position(event_id):
    POSITION_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Write a second file and rename it, so a crash never leaves a half-written position.
    temporary_file = POSITION_FILE.with_suffix(".part")
    temporary_file.write_text(event_id)
    temporary_file.replace(POSITION_FILE)


def open_stream(position):
    headers = {"User-Agent": config.USER_AGENT, "Accept": "text/event-stream"}
    if position is not None:
        # Wikimedia then sends everything after this event, so we miss nothing.
        headers["Last-Event-ID"] = position
    request = urllib.request.Request(config.STREAM_URL, headers=headers)
    # Edits arrive every second, so 60 quiet seconds mean that the connection is dead.
    return urllib.request.urlopen(request, timeout=60)
