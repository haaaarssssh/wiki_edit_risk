# Step 7: scoring live edits

`streaming/score_stream.py` is a Spark job that never ends. Every 30 seconds it takes the new edits from Kafka, drops repeats, looks up how many edits each user made before, runs the model, and saves the scores as Parquet.

```
docker compose up -d --build scorer
docker compose logs -f scorer
docker compose exec producer python3 streaming/check_scored.py
```

`check_scored.py` compares Kafka with the saved files and reports lost or repeated edits.

## Same features as in training

Live edits are first put into the same shape as `fact_edit`. After that they go through `model_features.sql`, the same file the training job uses. With two copies of that logic, sooner or later one would change and the other wouldn't.

One difference is left. Past edit counts come from the dump, so they're a bit old, and people who joined after it count as having none.

The lookup is by user name, because live edits don't have a user id. A few names in `dim_user` belong to more than one user, and joining on those would save an edit twice, so `known_users.sql` keeps one row per name.

## Surviving a crash

Spark writes down in a checkpoint folder which messages belong to which batch. After a crash it runs the unfinished batch again with the same number and the same messages. Each batch writes to its own folder (`batch_id=12`) and overwrites it, so a second try replaces the first.

To test it I killed the job, had the producer send old edits again, and removed the "finished" mark of a batch that was already saved. Kafka ended up with 33 messages for 22 different edits. All 22 were saved, once each.

To drop repeats, Spark has to remember the ids it has seen. It forgets them once they're an hour older than the newest edit (the watermark), or they'd fill up the memory. Anything that arrives later than that is ignored.

## Watch out for

**Never delete just one of `checkpoint` and `scored`.** Without the checkpoint, batch numbers start again at 0 and overwrite old results. Don't edit files inside the checkpoint either. I tried, and the job stopped with `offset log for batch ... doesn't exist`. If that happens, delete both folders and start again.

If the job is off for more than 7 days, Kafka will have deleted some of the edits, and Spark complains that `Some data may have been lost`.

Each batch makes at least one small file. That's fine for a few weeks, but after that they should be merged.
