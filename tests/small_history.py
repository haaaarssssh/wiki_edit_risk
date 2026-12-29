"""Make a very small history dump, so that tests need no download.

How to use: from tests.small_history import make_line, save_dump
"""
import bz2

from columns import COLUMNS

# One normal edit. A test only writes down the values that it wants to be different.
NORMAL_EDIT = {
    "event_entity": "revision",
    "event_type": "create",
    "event_timestamp": "2026-01-01 10:00:00.0",
    "event_user_id": "10",
    "event_user_text_historical": "Ana",
    "event_user_is_anonymous": "false",
    "event_user_is_temporary": "false",
    "event_user_revision_count": "5",
    "page_id": "1",
    "page_title_historical": "Cat",
    "page_namespace_historical": "0",
    "revision_id": "101",
    "revision_minor_edit": "false",
    "revision_text_bytes": "500",
    "revision_text_bytes_diff": "20",
    "revision_is_deleted_by_page_deletion": "false",
    "revision_is_identity_reverted": "false",
}


def make_line(changes):
    """Return one line of the dump: 78 values with tabs between them."""
    event = NORMAL_EDIT | changes  # "|" joins two dictionaries, and the second one wins
    values = []
    for name in COLUMNS:
        values.append(event.get(name, ""))  # the real dump also writes missing values as ""
    return "\t".join(values)


def save_dump(folder, lines):
    folder.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines) + "\n"
    (folder / "2026-01.tsv.bz2").write_bytes(bz2.compress(text.encode("utf-8")))
