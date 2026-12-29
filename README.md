# Wikipedia Edit Risk

![tests](https://github.com/haaaarssssh/wiki_edit_risk/actions/workflows/tests.yml/badge.svg)

Anyone can edit Wikipedia, and about one in ten edits on Simple English Wikipedia gets undone within 48 hours. This project tries to guess which ones. It trains on the full edit history (11 million edits), scores new edits as they happen, then goes back two days later to see if it was right.

![Dashboard](docs/dashboard.png)

Everything runs on one laptop in Docker: Spark, Airflow, Kafka, DuckDB, MLflow and Streamlit.

## How it fits together

```
history dump -> clean Parquet -> fact and dimension tables -> model
                                                                |
live edits -> Kafka -> Spark Streaming (dedupe and score) <-----+
                              |
                              v
                        scored edits -> check after 48 hours -> dashboard
```

The batch half is in `batch/` and `model/`, the live half is in `streaming/`, and most of the table logic is plain SQL in `batch/sql/`. Airflow can run the batch jobs up to the table checks.

## Running it

You need Docker with about 3.5 GB of memory and roughly 12 GB of free disk. The first build and the dump are about 1 GB each, so expect some waiting.

```
git clone https://github.com/haaaarssssh/wiki_edit_risk.git
cd wiki_edit_risk
docker compose up -d --build spark
docker compose exec spark python3 -m pytest
```

If the tests pass, get the data and load it:

```
docker compose exec spark python3 batch/download.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/load_history.py
docker compose exec spark python3 batch/count_lines.py
```

`count_lines.py` counts the raw file again without Spark. Its number should match the one the load printed.

Then build the tables and train:

```
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/build_tables.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/check_tables.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g model/train.py
```

Now the live part can start:

```
docker compose up -d --build producer scorer checker dashboard
```

The dashboard is at http://localhost:8501. Simple English Wikipedia only gets about one edit a minute, so give it a few minutes.

A few other commands:

```
docker compose exec spark python3 analysis/run_queries.py              # ten questions about the history
docker compose exec producer python3 streaming/check_scored.py         # were any live edits lost or repeated?
docker compose exec producer python3 streaming/report.py               # live precision and recall, after 48 hours
docker compose down                                                    # stop everything, keep the data
```

To use Airflow, stop the live part first (it needs about 2.4 GB), run `docker compose up -d --build airflow`, and trigger `wiki_edit_risk` at http://localhost:8081. It doesn't train the model.

For another wiki, change the two wiki settings in `config.py` and load, build and train again.

## Results

The model is a logistic regression. I compared it with the simplest rule I could think of, "logged-out edits are risky", on edits from January to November 2026 that it never saw in training:

| | Precision | Recall | F1 |
|---|---|---|---|
| Logged-out rule | 0.260 | 0.504 | 0.343 |
| Model | 0.281 | 0.644 | 0.392 |

It's better than the rule, but not by a lot. It catches about two thirds of the reverts, and roughly 7 out of 10 flags are false alarms. That could help someone decide what to look at first. It's nowhere near good enough to undo edits by itself.

I don't have live precision yet. Scoring started on 29 December 2026, and the first edits are due for checking on 31 December.

On the data side, the November 2026 dump has 15,272,744 lines, and Spark and the plain Python count agree on that. 11,067,364 of them are edits. Loading them takes about 4 minutes on 4 cores. Switching one slow join to a broadcast join took it from 3.4 to 1.6 seconds ([details](docs/step-04.md)).

## Known problems

- The training label and the live check aren't quite the same thing. Training uses exact reverts from the dump, and the live check uses Wikipedia's `mw-reverted` tag. About 93% of the edits with the training label also have the tag. [More here](docs/step-08.md).
- Only reverts back to an exact older version count in training. If someone fixes a bad edit by hand, it's missed.
- Past edit counts for live users come from the dump, so anyone who joined after it looks brand new.
- Big wikis such as English Wikipedia split their dump into many files. The download script only handles wikis with a single file.

## More detail

I built this in ten steps, with notes for each one: [loading](docs/step-01.md), [tables and queries](docs/step-02.md), [Airflow](docs/step-03.md), [join tuning](docs/step-04.md), [model](docs/step-05.md), [Kafka](docs/step-06.md), [streaming](docs/step-07.md), [checking predictions](docs/step-08.md), [dashboard](docs/step-09.md) and [tests](docs/step-10.md). Every table and column is in the [data dictionary](docs/data-dictionary.md).
