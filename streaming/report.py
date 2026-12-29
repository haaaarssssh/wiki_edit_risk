"""Show precision and recall on live edits, for the model and the simple rule.

How to run: docker compose exec producer python3 streaming/report.py
"""
from streaming.live_tables import (
    first_check_time, has_scored_edits, measure_live_results, open_live_tables,
)


def print_outcomes(connection):
    counts = connection.sql(
        "SELECT outcome, COUNT(*) FROM outcomes GROUP BY outcome ORDER BY outcome"
    ).fetchall()
    for outcome, edit_count in counts:
        print(f"Checked edits, {outcome}: {edit_count:,}")

    # The tag does not say when the revert happened. A late check can include late reverts.
    longest_wait = connection.sql(
        "SELECT MAX(DATE_DIFF('hour', edited_at, checked_at)) FROM scored JOIN outcomes "
        "ON scored.revision_id = outcomes.revision_id"
    ).fetchone()[0]
    print(f"Longest time between an edit and its check: {longest_wait} hours")


def main():
    if not has_scored_edits():
        print("No scored edits yet.")
        return
    connection = open_live_tables()
    print(f"Scored edits: {connection.sql('SELECT COUNT(*) FROM scored').fetchone()[0]:,}")
    results = measure_live_results(connection)
    if len(results) == 0:
        first_check = first_check_time(connection)
        print(f"No checked edits yet. The first one is due at {first_check:%Y-%m-%d %H:%M} UTC.")
        return

    print_outcomes(connection)
    for result in results:
        print(f"{result['name']}: precision {result['precision']:.3f}, "
              f"recall {result['recall']:.3f}")
        print(f"  {result['correct_flags']} correct flags, {result['false_alarms']} false alarms, "
              f"{result['missed_reverts']} missed reverts, {result['correct_passes']} correct passes")


if __name__ == "__main__":
    main()
