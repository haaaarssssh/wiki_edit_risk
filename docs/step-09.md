# Step 9: the dashboard

![The dashboard](dashboard.png)

```
docker compose up -d --build dashboard
```

It's at http://localhost:8501, and only your own computer can open it. The page shows how many edits were scored and flagged, whether the predictions were right, edits per hour, and the 50 newest edits with links to Wikipedia. It shows the type of user but not the name.

It's a Streamlit script, `dashboard/app.py`, that reads the Parquet files through DuckDB every 10 seconds. It never touches Kafka or the scoring job, so if the page breaks, scoring carries on. The precision numbers come from the same functions as `streaming/report.py`.

A new edit takes roughly 10 to 60 seconds to appear, mostly waiting for the scorer's 30-second batch. I left the page open to check, and it went from 43 to 45 edits without a reload.

Until some edits have been checked, the page gives the date of the first check instead of a precision of 0%, because zero would look like a result. With fewer than 100 reverts it shows a warning. I tested that part with made-up outcomes in a throwaway copy, since there are no real ones yet.

It reads every scored file on each refresh, which will get slow after some weeks of small files. Hours with no edits are missing from the chart instead of showing as zero.

If the newest edit looks old, check `docker compose logs producer` and `docker compose logs scorer`. The page itself won't warn you.
