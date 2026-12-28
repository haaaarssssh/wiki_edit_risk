# Step 3: run everything with Airflow

## What we built
One Airflow DAG that runs our four jobs in order.

```
download >> load_history >> build_tables >> check_tables
```

A **DAG** is a list of tasks with arrows between them. The arrows never make a loop.

## Why this tool
- **Order:** a task starts only if the task before it worked. Bad data does not move forward.
- **Trying again:** the download can fail because of the internet, so Airflow tries it two more times.
- **Schedule:** it can run once a month, after a new dump appears.
- **History:** a web page shows each run, how long it took, and its log.

A simple shell script could run the jobs in order. It would not give us the history, the retries or the web page.

## How the code works
1. `airflow/Dockerfile` installs Airflow on top of the same Spark image. So a task can run the same `spark-submit` command that we ran by hand.
2. `dags/wiki_edit_risk.py` describes the DAG. Each task is a `BashOperator`, which runs one command.
3. If the command ends with an error code, the task fails. That is why our checks use `sys.exit("message")`.
4. The checks moved from `build_tables.py` to `check_tables.py`, so the web page shows clearly which part failed.

### Why running it twice is safe
This property is called **idempotent**: the result is the same after one run or many.
- The download is skipped if the file is already there with the right size.
- The Spark jobs write with `overwrite`, so new files replace the old ones.
- `max_active_runs=1` stops two runs from writing to the same folder together.

### Settings for a small computer
- `PARALLELISM: 1` runs one task at a time.
- Airflow runs in one container with a small built-in database (SQLite). A company would use PostgreSQL and more than one container.
- There is no login page. This is safe only because the port is closed to other computers.

## Commands
```
docker compose up -d --build airflow
```
Open http://localhost:8081, switch on `wiki_edit_risk`, and press Trigger. Or use the terminal:
```
docker compose exec airflow airflow dags unpause -y wiki_edit_risk
docker compose exec airflow airflow dags trigger wiki_edit_risk
```
To free the memory again: `docker compose stop airflow`.

Do not run the Spark jobs by hand while a DAG run is active. Both would write to the same folders.

## Real results
We ran the whole DAG three times on 28 December 2026: one scheduled run and two that we triggered.
All three worked. The two triggered runs gave the same row counts:

| Table | Run 1 | Run 2 |
|---|---|---|
| fact_edit | 11,067,364 | 11,067,364 |
| dim_user | 195,873 | 195,873 |
| dim_page | 1,266,613 | 1,266,613 |
| dim_date | 9,329 | 9,329 |

All eight checks found 0 bad rows in both runs.

| Task | Run 1 | Run 2 |
|---|---|---|
| download (file already there) | 2 s | 2 s |
| load_history | 245 s | 241 s |
| build_tables | 46 s | 45 s |
| check_tables | 23 s | 24 s |

The highest memory use we saw was 2.1 GB, of the 2.4 GB that the container may use. We measured about every 10 seconds, so the real peak may be higher.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| A run stays "queued" | The DAG is switched off, or another run is active | Switch it on, or wait |
| A run starts by itself after you switch the DAG on | Airflow starts the latest scheduled run that it missed | This is normal. `catchup=False` stops it from starting all the older ones |
| `can't open file 'batch/download.py'` | The task has no `cwd="/app"` | Add it to the task |
| The DAG is missing from the page | The file has a Python error | `docker compose exec airflow airflow dags list-import-errors` |
| A task fails with exit code 137 or -9 | Not enough memory | Close other containers, or use `local[2]` |

## Interview questions
**1. What is a DAG?**
A set of tasks with a fixed order and no loops. Airflow uses it to know what can run next.

**2. What does idempotent mean, and why does it matter?**
Running a job again gives the same result. It matters because Airflow tries again after a failure, and that must not double the data.

**3. Does Airflow process the data?**
No. It only starts commands and watches them. Spark does the work.

**4. Why does only the download have retries?**
An internet problem can go away by itself. A failed data check will fail again with the same data, so a person must look at it.

**5. What happens if `load_history` fails?**
`build_tables` and `check_tables` do not start. The old tables stay as they were.
