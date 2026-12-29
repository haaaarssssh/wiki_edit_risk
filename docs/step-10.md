# Step 10: tests

```
docker compose up -d --build spark
docker compose exec spark python3 -m pytest
```

There are 17 tests, and they take about 30 seconds. They run on a few made-up rows, so they don't need the dump, Kafka or the internet. GitHub runs the same command in the same image on every push (`.github/workflows/tests.yml`).

I didn't try to test everything. The tests cover mistakes that wouldn't crash anything but would make the results wrong:

- `test_pipeline.py` runs the real load and table jobs on a four-line dump. It checks the 48-hour label, the "unknown" rows, running twice, and that a line with too many columns stops the load.
- `test_model.py` checks the metrics against numbers worked out by hand, the split by time, and that nothing from the future is a feature.
- `test_live_features.py` checks that a live edit and the same edit from the dump get identical features.
- `test_producer.py` pretends Kafka is down and checks that the edit isn't skipped.
- `test_outcomes.py` checks that edits aren't looked up before 48 hours, and that deleted ones don't count.

To see if the tests can actually fail, I put seven bugs into copies of the code, one at a time: a 72-hour label, counting the edit itself as a past edit, keeping the last 48 hours of the dump, not recognising IP addresses, saving the stream position too early, checking after 40 hours, and counting deleted edits. Each one made at least one test fail.

I also followed the README in a fresh copy of the project, on the full data (the dump was linked in, not downloaded again). The row counts and the model results matched. It did turn up one bug: on a fresh install the checker kept crashing until the first edit was scored, because there were no files to read yet. That's fixed and has its own test.

The tests don't cover the real Kafka connection, the removal of repeats inside Spark (`streaming/check_scored.py` checks that on real data), the Airflow DAG or how the dashboard looks. They also say nothing about whether the model is any good.

If you get `No module named pytest` or `No module named pyspark`, the container is older than this step. The first command above rebuilds it.
