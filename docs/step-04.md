# Step 4: make a slow join faster

## What we built
One question in two versions, and a script that times both and saves their plans.
The question is: how often are edits reverted, for each kind of page?
It joins `fact_edit` (11,067,364 rows) with `dim_page` (1,266,613 rows).

## The problem
Rows with the same `page_id` must meet on the same core. There are two common ways to do this.

- **Sort-merge join:** Spark moves both tables, so that equal ids land together, and then sorts them. Moving rows like this is called a **shuffle**. It is slow, because the data is written to disk and read again.
- **Broadcast join:** Spark copies the small table to every worker. The big table stays where it is.

Spark uses a broadcast by itself only if it thinks the table is smaller than 10 MB. The files of `dim_page` take 57 MB, so Spark chose the sort-merge join.

## The change
One line in `tuning/after.sql`:
```
SELECT /*+ BROADCAST(dim_page) */
```
This is a **hint**. It tells Spark which join we want. It does not change the answer.

## How the code works
1. `tuning/compare_joins.py` runs each query once without counting the time. The first run is slow because Spark is still warming up.
2. It saves the plans in `tuning/before_plan.txt` and `tuning/after_plan.txt`.
3. It stops if the two answers are different. A fast wrong answer is useless.
4. It times each query five times, taking turns, and compares the medians.

## Commands
```
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g tuning/compare_joins.py
```

## Real results
Run on 29 December 2026, with 4 cores and 1 GB for Spark.

| Run | Before | After |
|---|---|---|
| 1 | 4.39 s | 2.03 s |
| 2 | 3.28 s | 1.90 s |
| 3 | 3.33 s | 1.55 s |
| 4 | 3.40 s | 1.62 s |
| 5 | 3.62 s | 1.57 s |
| **Median** | **3.40 s** | **1.62 s** |

The new query takes about half the time (2.1 times faster).

| In the plan | Before | After |
|---|---|---|
| Kind of join | SortMergeJoin | BroadcastHashJoin |
| Edits moved in a shuffle | 11.1 million rows, 253.3 MiB | none |
| Pages moved | 38.7 MiB in a shuffle | 73.9 MiB as a broadcast |

A small shuffle remains in both plans. It is for GROUP BY and ORDER BY, not for the join.

### Limits of this test
- The query was already short. We saved about 2 seconds, not hours.
- Everything ran on one computer. On a real cluster a shuffle also uses the network, so the difference could be larger. We did not test that.
- A broadcast table must fit in memory. This is safe for 74 MiB. It would fail for a very big table.
- `dim_page` grows over time. The hint must be checked again if we use a much larger wiki.

## How to read a plan
Read from the bottom to the top. `Scan` reads files, `Exchange` is a shuffle, and `BroadcastExchange` is the copy of the small table.
Look under **Final Plan**. Spark can change its plan while the query runs, which is called Adaptive Query Execution.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| The plan still says SortMergeJoin | The name in the hint is wrong. Spark only prints a warning | Use the same table name, or alias, as in the query |
| `Java heap space`, or `Not enough memory to build and broadcast` | The broadcast table is too big | Remove the hint |
| Times change a lot between runs | Other programs are using the computer | Close them, and use the median |

## Interview questions
**1. What is a shuffle, and why is it slow?**
Spark moves rows between partitions so that equal keys meet. The rows must be written, moved, read and often sorted.

**2. When is a broadcast join a bad idea?**
When the smaller table does not fit in memory. Every worker needs its own copy, so the job can run out of memory.

**3. Why did Spark not choose the broadcast join by itself?**
The table looked larger than the limit, `spark.sql.autoBroadcastJoinThreshold`, which is 10 MB by default.

**4. Why use a hint, and not raise that limit?**
The limit changes every join in the job. The hint changes only one, and a reader can see it in the SQL.

**5. How do you know that the test was fair?**
Same data, same settings, same answer. We did not count the first run, took turns, ran each query five times and used the median.
