# Step 1: load the edit history

## What we built
A download script, a Spark job and a separate line counter.
Together they turn one big text file into a clean table with one row per edit.

## Why these tools
- **Spark** cuts a big file into pieces and works on several pieces at once. It does not need to hold the whole file in memory.
- **Parquet** stores data column by column. A query that needs 2 columns reads only those 2. It also remembers the column types, which a text file does not.
- **SQL files** keep the table rules in one place that is easy to read.
- **Docker** gives everyone the same Spark and Java versions.

## How the code works
1. `config.py` holds the wiki name, folders and download address.
2. `batch/download.py` tries recent months, newest first. It saves to a `.part` file and renames it only when the size is right.
3. `batch/load_history.py` cuts each line at the tabs and counts the columns. If any line does not have 78, it stops.
4. `batch/sql/select_edits.sql` keeps only edits, renames the columns and sets their types.
5. The job writes Parquet, reads it again, and compares the number of rows with the raw data.
6. `batch/count_lines.py` counts lines without Spark. This is an independent check.

### Avoiding data leakage
The dump has two versions of some columns. `page_title` is today's title, and `page_title_historical` is the title at the time of the edit. We use the historical ones, because a live model cannot see the future.

## Commands
See "How to run it" in the [README](../README.md). While a job runs, the Spark page is at http://localhost:4040.

## Real results
Dump `2026-11`, Simple English Wikipedia, run on 28 December 2026.

| Check | Result |
|---|---|
| Lines counted by Spark | 15,272,744 |
| Lines counted without Spark | 15,272,744 |
| Lines without 78 columns | 0 |
| Edits in the raw dump | 11,067,364 |
| Edits saved | 11,067,364 |
| Edits saved after a second run | 11,067,364 |
| Duplicate or missing revision ids | 0 |
| Edits without a page number | 35,707 |
| Edits reverted at any time | 1,556,525 (14.06%) |
| Edits reverted within 48 hours | 1,115,026 (10.07%) |
| Size of the dump / the Parquet files | 956 MB / 457 MB |
| Time for one load, on 4 cores | about 4 minutes 15 seconds |

The Parquet files are smaller partly because we keep only edits and only 20 columns.
All 35,707 edits without a page number are on pages that were deleted later.
About 28% of reverted edits were reverted after more than 48 hours, so `is_reverted` alone is not our label.
The newest edit is from 2026-12-01 07:34 UTC, a little after the month in the file name. Use the newest `edited_at`, not the file name, when leaving out the last 48 hours.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| `No dump in data/raw/...` | The download has not finished | Run `batch/download.py` |
| `Got ... of ... bytes` | The connection was cut | Run the download again. It starts from the beginning |
| `Stopped: every line must have 78 columns` | Wikimedia changed the format, or `columns.py` was changed | Compare `columns.py` with the Wikimedia documentation |
| `No module named config` | The script was run outside the container | Use `docker compose exec spark ...` |
| Exit code 137, or `Java heap space` | Not enough memory | Use `local[2]`, or close other programs |

## Interview questions
**1. What is a partition, and why did Spark make several from one file?**
A partition is one piece of the data, and one core works on one piece at a time. We set the piece size to 16 MB. Spark can cut a bz2 file because bz2 is made of separate blocks.

**2. Which lines make Spark do real work?**
Actions, such as `collect()`, `first()`, `show()` and writing Parquet. Lines such as `select` only add to a plan. Spark waits so that it can improve the whole plan first.

**3. Why does running the job twice not double the rows?**
We write with `overwrite`, so new files replace the old ones. We also read only one dump file, because each dump holds the full history.

**4. Why check the column count before setting types?**
The file has no header, so we find columns by position. If a column is added in the middle, every value after it moves, and we would save wrong data without any error.

**5. Why count the lines again without Spark?**
Spark could split lines differently from what we expect. A second method that shares no Spark code can show that mistake.
