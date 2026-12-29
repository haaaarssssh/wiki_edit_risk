"""Ask Wikipedia whether each scored edit was reverted, 48 hours after it was made.

How to run: docker compose up -d checker      (checks every 30 minutes)
How to watch it: docker compose logs -f checker
"""
import datetime
import json
import pathlib
import time
import urllib.parse
import urllib.request

import config
from streaming.live_tables import has_scored_edits, open_live_tables

EDITS_PER_REQUEST = 50  # Wikipedia's limit for normal users
SECONDS_BETWEEN_CHECKS = 30 * 60
# One request per second was too fast in our test: Wikipedia answered "429 Too Many Requests".
SECONDS_BETWEEN_REQUESTS = 10


def utc_now():
    # DuckDB compares this with times that have no time zone, so remove the zone.
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def find_due_edits(connection):
    newest_allowed = utc_now() - datetime.timedelta(hours=config.HOURS_BEFORE_CHECK)
    query = pathlib.Path("streaming/due_edits.sql").read_text()
    rows = connection.execute(query, {"newest_allowed": newest_allowed}).fetchall()
    revision_ids = []
    for row in rows:
        revision_ids.append(row[0])
    return revision_ids


def ask_wikipedia(revision_ids):
    id_texts = []
    for revision_id in revision_ids:
        id_texts.append(str(revision_id))
    parameters = {
        "action": "query",
        "prop": "revisions",
        "rvprop": "ids|tags",
        "revids": "|".join(id_texts),
        "format": "json",
        "formatversion": "2",
    }
    url = f"https://{config.WIKI_DOMAIN}/w/api.php?{urllib.parse.urlencode(parameters)}"
    request = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        answer = json.load(response)
    # Wikipedia reports errors inside a normal answer. Without this check, a failed
    # request would look as if all 50 edits had been deleted.
    if "query" not in answer:
        raise OSError(f"Wikipedia could not answer: {answer}")
    return answer["query"]


def read_outcomes(revision_ids, answer):
    """Return one row (revision_id, outcome, checked_at) for each edit."""
    outcomes = {}
    # Wikipedia does not return edits whose page was deleted, so start with "deleted".
    for revision_id in revision_ids:
        outcomes[revision_id] = "deleted"
    for page in answer.get("pages", []):
        for revision in page.get("revisions", []):
            if "mw-reverted" in revision["tags"]:
                outcomes[revision["revid"]] = "reverted"
            else:
                outcomes[revision["revid"]] = "kept"

    checked_at = utc_now()
    rows = []
    for revision_id in outcomes:
        rows.append([revision_id, outcomes[revision_id], checked_at])
    return rows


def save_outcomes(connection, rows):
    folder = pathlib.Path(config.OUTCOMES_FOLDER)
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"first_revision_{rows[0][0]}.parquet"
    # Write to a .part file first, so a crash never leaves a broken Parquet file.
    partial = target.with_suffix(".part")
    connection.execute(
        "CREATE OR REPLACE TABLE new_rows (revision_id BIGINT, outcome VARCHAR, checked_at TIMESTAMP)"
    )
    connection.executemany("INSERT INTO new_rows VALUES (?, ?, ?)", rows)
    connection.execute(f"COPY new_rows TO '{partial}' (FORMAT parquet)")
    partial.replace(target)


def check_due_edits():
    if not has_scored_edits():
        print("No scored edits yet")
        return
    connection = open_live_tables()
    due_edits = find_due_edits(connection)
    print(f"{utc_now():%Y-%m-%d %H:%M} UTC: {len(due_edits)} edits to check")
    for start in range(0, len(due_edits), EDITS_PER_REQUEST):
        group = due_edits[start:start + EDITS_PER_REQUEST]
        rows = read_outcomes(group, ask_wikipedia(group))
        save_outcomes(connection, rows)
        time.sleep(SECONDS_BETWEEN_REQUESTS)
    connection.close()


def main():
    while True:
        try:
            check_due_edits()
        except OSError as error:
            # This includes "429 Too Many Requests". Stop for now. Unchecked edits stay on
            # the list, so the next round continues where this one stopped.
            print(f"Could not reach Wikipedia: {error}")
        time.sleep(SECONDS_BETWEEN_CHECKS)


if __name__ == "__main__":
    main()
