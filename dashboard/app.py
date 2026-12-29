"""Dashboard: live edits, risk scores and how good the predictions are.

How to run: docker compose up -d dashboard, then open http://localhost:8501
"""
import pathlib

import streamlit

import config
from streaming.live_tables import first_check_time, measure_live_results, open_live_tables

FOLDER = pathlib.Path("dashboard")
# With fewer reverts than this, one single edit changes the result a lot.
ENOUGH_REVERTS = 100
# Blue and orange are easy to tell apart, also for most color-blind people.
CHART_COLORS = ["#257de0", "#f47230"]


def show_numbers(connection):
    total, risky, newest = connection.sql(
        "SELECT COUNT(*), COUNT_IF(is_risky), MAX(edited_at) FROM scored"
    ).fetchone()
    left, middle, right = streamlit.columns(3)
    left.metric("Scored edits", f"{total:,}")
    middle.metric("Flagged as risky", f"{risky:,} ({100 * risky / total:.0f}%)")
    right.metric("Newest edit (UTC)", f"{newest:%d %b, %H:%M:%S}")


def show_results(connection):
    streamlit.subheader("Were the predictions right?")
    results = measure_live_results(connection)
    if len(results) == 0:
        # Show no number at all before real checks exist. A zero would look like a result.
        first_check = first_check_time(connection)
        streamlit.info(
            f"No results yet. We check each edit {config.HOURS_BEFORE_CHECK} hours after it was "
            f"made. The first check is due on {first_check:%d %B %Y at %H:%M} UTC."
        )
        return

    reverts = results[0]["correct_flags"] + results[0]["missed_reverts"]
    if reverts < ENOUGH_REVERTS:
        streamlit.warning(
            f"Only {reverts} reverted edits so far. Wait for about {ENOUGH_REVERTS} before "
            "you trust these numbers."
        )
    for result in results:
        name, precision, recall = streamlit.columns(3)
        name.markdown(f"**{result['name'].capitalize()}**")
        precision.metric("Precision", f"{result['precision']:.1%}")
        recall.metric("Recall", f"{result['recall']:.1%}")
    streamlit.caption(
        "Precision: of the flagged edits, how many were reverted. "
        "Recall: of the reverted edits, how many were flagged."
    )


def show_chart(connection):
    streamlit.subheader("Scored edits per hour (UTC)")
    edits_per_hour = connection.sql((FOLDER / "edits_per_hour.sql").read_text()).df()
    # Text labels, because Streamlit would change real times to the reader's time zone.
    edits_per_hour["hour"] = edits_per_hour["hour"].dt.strftime("%d %b %H:00")
    streamlit.bar_chart(
        edits_per_hour,
        x="hour",
        y=["Not flagged", "Flagged as risky"],
        x_label="",
        y_label="Edits",
        color=CHART_COLORS,
        sort=False,  # keep the order from the SQL file, which is the order of time
    )


def show_recent_edits(connection):
    streamlit.subheader("Newest edits")
    edits = connection.sql((FOLDER / "recent_edits.sql").read_text()).df()
    edits["edited_at"] = edits["edited_at"].dt.strftime("%d %b %H:%M:%S")
    edits["revision_id"] = f"https://{config.WIKI_DOMAIN}/?diff=" + edits["revision_id"].astype(str)
    edits.columns = ["Time (UTC)", "Page", "User", "Bytes changed", "Risk score", "Flag",
                     "Outcome", "Edit"]
    link = streamlit.column_config.LinkColumn(display_text="open")
    streamlit.dataframe(edits, hide_index=True, column_config={"Edit": link})


def show_live_page():
    if len(list(pathlib.Path(config.SCORED_FOLDER).glob("*/*.parquet"))) == 0:
        streamlit.info("No scored edits yet. Start the producer and the scorer, then wait.")
        return
    connection = open_live_tables()
    show_numbers(connection)
    show_results(connection)
    show_chart(connection)
    show_recent_edits(connection)
    connection.close()


streamlit.set_page_config(page_title="Wikipedia Edit Risk", layout="wide")
streamlit.title("Wikipedia Edit Risk")
streamlit.caption(f"Live edits from {config.WIKI_DOMAIN}. This page updates every 10 seconds.")
# A fragment is a part of the page that runs again by itself, without reloading the page.
refresh_live_page = streamlit.fragment(show_live_page, run_every="10s")
refresh_live_page()
