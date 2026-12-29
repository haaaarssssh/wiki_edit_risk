# Step 4: making a join faster

The query asks how often edits are reverted for each kind of page. It joins `fact_edit` (11 million rows) with `dim_page` (1.3 million rows).

By default Spark picked a sort-merge join. It moves both tables around so that equal page ids end up together, then sorts them. Moving 11 million rows is most of the work.

The page table is small enough to copy to every worker, and then the big table can stay where it is. Spark does this by itself for tables under 10 MB, but the `dim_page` files are 57 MB. So `tuning/after.sql` asks for it:

```sql
SELECT /*+ BROADCAST(dim_page) */
```

| | Before | After |
|---|---|---|
| Median of 5 runs | 3.40 s | 1.62 s |
| Join | SortMergeJoin | BroadcastHashJoin |
| Edits moved | 11.1 million rows, 253.3 MiB | none |
| Pages moved | 38.7 MiB | 73.9 MiB, as a broadcast |

About twice as fast, for a one-line change. The full plans are in `tuning/before_plan.txt` and `tuning/after_plan.txt`.

To run it again:

```
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g tuning/compare_joins.py
```

The script runs each query once as a warm-up, checks that both give the same answer, then times them in turns.

## Before reading too much into this

It saved two seconds, not hours. It also ran on one machine. On a cluster the shuffle would go over the network, so the gap might be bigger, but I haven't tested that.

A broadcast table has to fit in memory. 74 MiB is fine, but a much bigger wiki would need another look.

A typo in the hint doesn't cause an error. Spark prints a warning and goes back to the slow join, so check the plan and not only the SQL.
