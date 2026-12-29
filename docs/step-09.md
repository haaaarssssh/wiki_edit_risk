# Step 9: the dashboard

## What we built
A web page that shows live edits, their risk scores, and how often the predictions were right.

![The dashboard](dashboard.png)

## Why this tool
**Streamlit** makes a web page from a normal Python script. We do not need HTML, JavaScript or a separate web server.
A company with many users would more often use a tool such as Superset, Grafana or Power BI.

## How the code works
1. `streaming/live_tables.py` opens the Parquet files with DuckDB. The report in the terminal uses the same functions, so both always show the same numbers.
2. `dashboard/app.py` has one small function for each part of the page.
3. `dashboard/edits_per_hour.sql` and `dashboard/recent_edits.sql` get the data for the chart and the table.
4. `streamlit.fragment(..., run_every="10s")` runs the page function again every 10 seconds.

The dashboard only reads files. If it breaks, the scoring job does not notice.

### Showing results honestly
- **Before any check is done, it shows no precision at all.** A zero would look like a bad result, when it really means "we do not know yet".
- **With fewer than 100 reverted edits, it shows a warning.** With 10 reverts, one single edit changes recall by 10 points.
- **The simple rule is shown next to the model**, so a reader can see whether the model is worth it.

## Commands
```
docker compose up -d --build dashboard
```
Open http://localhost:8501. Only your own computer can open this page.
For new edits, these must also run: `docker compose up -d producer scorer checker`.

## Real results
Tested on 29 December 2026.

| Test | Result |
|---|---|
| Left the page open without reloading it | It changed from 43 to 45 scored edits by itself |
| No scored edits | The page says so, without an error |
| No checked edits | The page shows the date of the first check |
| Checked edits, tested with made-up outcomes in a temporary copy | Precision, recall and the warning appear |
| Memory | about 190 MB |

An edit appears after about 10 to 60 seconds. It waits for the next batch of the scorer (30 seconds), and then for the page to refresh (10 seconds).

### Limits
- It reads all scored files every 10 seconds. This is fine for some weeks, but slow with very many small files.
- Hours without any edit are missing from the chart. They are not shown as zero.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| The page does not open | The service is not running | `docker compose logs dashboard` |
| `No scored edits yet` | The scorer has not saved anything | Start the producer and the scorer |
| The newest edit is old | The producer has stopped, or the wiki is quiet | `docker compose logs producer` |
| `No module named streamlit` | The container uses the old image | `docker compose up -d --build dashboard` |

## Interview questions
**1. How does the page update by itself?**
A Streamlit fragment runs one function again every 10 seconds, and only that part of the page changes.

**2. Why does the dashboard not read from Kafka?**
Kafka has the raw edits, but not the scores. Reading the saved files also keeps the dashboard separate from the scoring job.

**3. Why not show 0% before there are results?**
Zero is a result. "Not known yet" is different, and mixing them would mislead the reader.

**4. How fresh is the data?**
Usually under one minute old. The batches of 30 seconds are the biggest part of the wait.

**5. What would you add for a team?**
A login, an alert when no edits arrive, and a chart of precision per week, to see if the model gets worse.
