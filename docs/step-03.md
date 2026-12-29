# Step 3: Airflow

The DAG in `dags/wiki_edit_risk.py` runs the batch jobs in order:

```
download >> load_history >> build_tables >> check_tables
```

It's scheduled for the 6th of each month, since a new dump appears a few days after a month ends. Each task runs the same command I'd type by hand. The Airflow image is built on the same Spark image as everything else.

If a task fails, the ones after it don't start, so bad data stops at the check. Only the download has retries. A network problem may go away by itself, but a failed check will fail again on the same data.

## Running it twice

A second run has to give the same result as the first. The download is skipped if the file is already there with the right size, the Spark jobs overwrite their output, and `max_active_runs=1` keeps two runs from writing to the same folders.

I triggered the full DAG twice and all four tables had the same row counts both times.

| Task | Run 1 | Run 2 |
|---|---|---|
| download (already there) | 2 s | 2 s |
| load_history | 245 s | 241 s |
| build_tables | 46 s | 45 s |
| check_tables | 23 s | 24 s |

## Using it

```
docker compose up -d --build airflow
```

Then open http://localhost:8081, switch on `wiki_edit_risk` and press Trigger. When you switch it on, Airflow may start a run by itself for the last scheduled date. That's normal.

Don't run the Spark jobs by hand while a DAG run is active, because both would write to the same folders. `docker compose stop airflow` frees the memory again. I saw it use up to 2.1 GB.

This is a laptop setup: one container, SQLite, one task at a time and no login page. The port is only open to your own computer, so don't change that without adding a login.

If the DAG doesn't show up on the page, `docker compose exec airflow airflow dags list-import-errors` usually says why.
