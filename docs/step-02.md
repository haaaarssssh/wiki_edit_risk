# Step 2: tables and queries

The edits go into a small star schema: `fact_edit` in the middle, with `dim_user`, `dim_page` and `dim_date` around it. Each table has its own SQL file in `batch/sql/`, and `batch/build_tables.py` runs them.

| Table | Rows |
|---|---|
| fact_edit | 11,067,364 |
| dim_user | 195,873 |
| dim_page | 1,266,613 |
| dim_date | 9,329 |

`batch/check_tables.py` then reads the saved tables back and runs eight checks, such as "no edit was lost" and "every edit has a matching user". All eight found 0 bad rows. Building and checking takes about a minute.

## Missing users and pages

2,048,718 edits have no user number and 35,707 have no page number. NULL never matches in a join, so an inner join would silently drop them. They get the number -1 instead, and each dimension has an "unknown" row for it. I couldn't use 0, because 7 edits really do have page number 0.

## What the queries say

The ten queries in `analysis/` run in DuckDB, which reads the Parquet files directly. All ten together take about 7 seconds.

Share of edits reverted within 48 hours:

| | |
|---|---|
| Not logged in (IP address) | 32.38% |
| Temporary account | 22.25% |
| Registered user | 4.73% |
| Bot | 4.77% |
| First edit of a known user | 20.79% |
| User with 1,000+ past edits | 2.74% |

The strongest pattern was on the page itself. Right after a reverted edit, the next edit on that page gets reverted 45.44% of the time. After a normal edit it's 7.03%. The model doesn't use this yet.

Weekends have fewer reverts (9.27% on Saturday, 9.57% on Sunday) than Monday to Thursday (12.6% to 13%). The median gap between two edits is 81 seconds for people and 209 seconds for bots. I haven't looked into why.

Two results are misleading. December 2026 shows a drop of 98.4%, but the dump only has a few hours of that month. And the list of top editors includes system accounts such as "MediaWiki message delivery", which aren't marked as bots.
