# Step 2: build the tables

## What we built
Four tables, eight checks and ten questions answered in SQL.

```
             dim_date
                |
dim_user --- fact_edit --- dim_page
```

This shape is called a **star schema**. The fact table is in the middle.

## Why these tools
- **Spark SQL** builds the tables. It already reads our Parquet files, and it can work on data bigger than memory.
- **DuckDB** answers the questions. It is a small database that runs inside Python, reads Parquet directly and needs no server.
- **A star schema** stores a page title once, not once for every edit. The names are easy to find, and the big table stays small.

## How the code works
1. `batch/build_tables.py` runs one SQL file for each table, and saves the result as Parquet.
2. `batch/check_tables.py` reads the saved tables back and runs `batch/sql/check_tables.sql`. If any rule fails, the job stops with an error.
3. `analysis/run_queries.py` opens the tables in DuckDB and runs the ten `.sql` files.
4. `batch/spark_tools.py` holds the two small functions that all Spark jobs use.

### The "unknown" rows
35,707 edits have no page number, and 2,048,718 have no user number.
NULL never matches anything in a join, so an inner join would drop these edits.
We give them the number -1, and each dimension has one row for -1.
We did not use 0, because 7 edits really have page number 0.

## Commands
```
docker compose up -d --build spark
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/build_tables.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/check_tables.py
docker compose exec spark python3 analysis/run_queries.py
```

## Real results
Dump `2026-11`, Simple English Wikipedia.

| Table | Rows |
|---|---|
| fact_edit | 11,067,364 |
| dim_user | 195,873 |
| dim_page | 1,266,613 |
| dim_date | 9,329 |

All eight checks found 0 bad rows. Building and checking took about 1 minute. The ten queries took about 7 seconds together.

What the queries show (reverted within 48 hours):

| Group | Reverted |
|---|---|
| Not logged in | 32.38% |
| Temporary account | 22.25% |
| Registered | 4.73% |
| Bot | 4.77% |
| First edit of a known user | 20.79% |
| User with 1,000 or more past edits | 2.74% |

- Saturday (9.27%) and Sunday (9.57%) have fewer reverts than Monday to Thursday (12.6% to 13%).
- After a reverted edit, the next edit on the page is reverted 45.44% of the time. After a normal edit, it is 7.03%.
- The median wait between two edits is 81 seconds for people and 209 seconds for bots. We have not studied why.

These numbers show that things happen together. They do not prove that one causes the other.

### Read these with care
- December 2026 has only a few hours of data, so its -98.4% change is not real.
- Some system accounts, such as "MediaWiki message delivery", are not marked as bots. They appear in the list of top editors.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| `No module named duckdb` | The container uses the old image | `docker compose up -d --build spark` |
| `Path does not exist: .../edits/...` | Step 1 has not run | Run `batch/load_history.py` |
| `Stopped: ... checks failed` | A table has bad rows | Read the list above that line. It names the rule |

## Interview questions
**1. What is the difference between a fact and a dimension table?**
A fact table stores events, such as edits. It is long and grows every day. A dimension table describes the things in those events, such as users and pages.

**2. What does LAG do?**
It reads a value from an earlier row in the same group. We use it to compare a month with the month before.

**3. What is the difference between ROW_NUMBER and GROUP BY?**
GROUP BY turns many rows into one. ROW_NUMBER keeps every row and adds a position, so we can keep the whole row in first place.

**4. Why does the fact table have its own `is_bot`, when `dim_user` has one too?**
The fact table has the status at the time of the edit. The dimension has the newest status. Using the newest one to train a model would be data leakage.

**5. How do you know that no edits were lost?**
We compare the row count of `fact_edit` with `edits`. We also use an anti join, which finds edits without a match in each dimension table.
