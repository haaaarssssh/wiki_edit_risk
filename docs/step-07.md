# Step 7: score live edits

## What we built
A Spark job that never ends. It reads edits from Kafka, removes repeats, gives each edit a risk score, and saves the result as Parquet.

```
Kafka --> remove repeats --> add past edit count --> 10 features --> model --> data/live/<wiki>/scored/
```

## Words to know
- **Micro-batch:** Spark does not handle edits one by one. Every 30 seconds it takes all new edits as one small batch.
- **Checkpoint:** a folder where Spark writes which Kafka messages belong to each batch, and which batches are finished.
- **State:** what Spark must remember between batches. Here it is the ids of edits it has already seen.
- **Watermark:** the rule for forgetting. Ours is 1 hour behind the newest edit.

## Why this tool
Spark Structured Streaming uses the same tables, SQL and model as our other jobs. So training and live scoring can share the same feature file. It also has the checkpoint, so we do not have to write our own.

## How the code works
1. `batch/sql/live_edits.sql` turns the JSON text into columns.
2. `streaming/score_stream.py` drops an edit if its `meta.id` was seen before.
3. `batch/sql/live_model_input.sql` looks up the user's past edits, and gives the live edits the same columns as `fact_edit`.
4. `batch/sql/model_features.sql` makes the 10 features. **It is the same file as in training**, so the two cannot become different by mistake.
5. The model gives a score. If the score is at or above the saved threshold, `is_risky` is true.
6. Each batch goes to its own folder, such as `batch_id=12`.

### Why a crash does not lose or repeat edits
Three things work together:
- **Kafka** still has the messages, so Spark can read them again.
- **The checkpoint** says which batch was not finished. Spark runs that batch again, with the same number and the same messages.
- **We overwrite the folder of that batch.** If the crash came after saving, the second run replaces the files and does not add more.

Together, this gives "exactly once" results, even though the producer only promises "at least once".

### Why the lookup uses one row per user name
Live edits have a user name, but no user id. In `dim_user`, a few different users have the same name.
Joining to two rows would save the edit twice. `batch/sql/known_users.sql` keeps one row per name.

## Commands
```
docker compose up -d --build scorer
docker compose logs -f scorer
docker compose exec producer python3 streaming/check_scored.py
```
The first command also starts Kafka, but not the producer. Start that with `docker compose up -d producer`.

## Real results
Tested on 29 December 2026.

| Test | Result |
|---|---|
| Killed the job while it was starting | It continued after the restart |
| Made the producer send old edits again while the job was dead | 33 messages, 22 different edits, 22 saved |
| Removed the "finished" mark of a saved batch, as if the job had crashed just before writing it | The batch ran again and replaced its file |
| Lost edits | 0 |
| Repeated edits | 0 |
| Memory | about 820 MB |

### Limits
- **Many small files.** Each batch makes at least one file. After some weeks there will be thousands, and reading becomes slow. A company would join them together every day.
- **Past edit counts are old.** They come from the dump. People who joined after it look new.
- **An edit more than 1 hour older than the newest one is ignored.** This can only happen if edits arrive far out of order. The producer sends them in order, even after a long stop.
- **Never delete only one of the folders `checkpoint` and `scored`.** Without the checkpoint, batch numbers start at 0 again and overwrite old results. Delete both, or neither.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| `Failed to find data source: kafka` | The image does not have the Kafka connector | `docker compose up -d --build scorer` |
| `offset log for batch ... doesn't exist` | Someone deleted files in the checkpoint by hand | Delete both `checkpoint` and `scored`, and start again |
| `Some data may have been lost` | The job was off for more than 7 days, so Kafka deleted messages | The missing edits are gone. Start again as above |
| No new scored edits | No new edits in Kafka | Look at `docker compose logs producer` |

## Interview questions
**1. What is the difference between a checkpoint and a watermark?**
A checkpoint remembers progress, so that the job can continue after a crash. A watermark decides when old ids can be forgotten, so that memory does not fill up.

**2. How do you get exactly-once results?**
Kafka can send the messages again, the checkpoint gives the same batch the same number, and we overwrite the folder of that batch.

**3. What is training-serving skew, and how did you avoid it?**
It means that features are calculated differently in training and in live scoring. We use one SQL file for both. One difference remains: the past edit count is old for live edits.

**4. Why not use a shorter batch time?**
We have about one edit per minute, so 30 seconds is fast enough. Shorter batches would make more small files.

**5. What happens if edits arrive faster than Spark can score them?**
They wait in Kafka. We read at most 5,000 messages per batch, so memory stays safe while the job catches up.
