"""Show precision and recall on live edits, for the model and the simple rule.

How to run: docker compose exec producer python3 streaming/report.py
"""
import datetime
import pathlib

import config
from model.metrics import calculate_metrics
from streaming.live_tables import open_live_tables


def print_first_check_time(connection):
    first_edit = connection.sql("SELECT MIN(edited_at) FROM scored").fetchone()[0]
    first_check = first_edit + datetime.timedelta(hours=config.HOURS_BEFORE_CHECK)
    print(f"No checked edits yet. The first one is due at {first_check:%Y-%m-%d %H:%M} UTC.")


def print_metrics(connection):
    query = pathlib.Path("streaming/live_outcomes.sql").read_text()
    for name, correct_flags, false_alarms, missed_reverts, correct_passes in connection.sql(
        query
    ).fetchall():
        metrics = calculate_metrics(correct_flags, false_alarms, missed_reverts, correct_passes)
        print(f"{name}: precision {metrics['precision']:.3f}, recall {metrics['recall']:.3f}")
        print(f"  {correct_flags} correct flags, {false_alarms} false alarms, "
              f"{missed_reverts} missed reverts, {correct_passes} correct passes")


def main():
    connection = open_live_tables()
    print(f"Scored edits: {connection.sql('SELECT COUNT(*) FROM scored').fetchone()[0]:,}")
    counts = connection.sql(
        "SELECT outcome, COUNT(*) FROM outcomes GROUP BY outcome ORDER BY outcome"
    ).fetchall()
    if len(counts) == 0:
        print_first_check_time(connection)
        return

    for outcome, edit_count in counts:
        print(f"Checked edits, {outcome}: {edit_count:,}")
    # The tag does not say when the revert happened. A late check can include late reverts.
    longest_wait = connection.sql(
        "SELECT MAX(DATE_DIFF('hour', edited_at, checked_at)) FROM scored JOIN outcomes "
        "ON scored.revision_id = outcomes.revision_id"
    ).fetchone()[0]
    print(f"Longest time between an edit and its check: {longest_wait} hours")
    print_metrics(connection)


if __name__ == "__main__":
    main()
