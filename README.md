# Wikipedia Edit Risk

## The problem
Anyone can edit Wikipedia. Some edits are bad, and other people undo them.
This project will predict whether an edit will be undone within 48 hours.

**Status:** step 9 of 10. Live edits get a risk score, and each one is checked after 48 hours. The first live results are due on 31 December 2026.

![The dashboard with live edits and risk scores](docs/dashboard.png)

## Diagram
```
Wikimedia dump (.tsv.bz2)
        |  batch/download.py
        v
   data/raw/<wiki>/
        |  batch/load_history.py  (Spark, checks 78 columns, keeps edits)
        v
   data/clean/edits/<wiki>/  (Parquet, one folder per year)
        |  batch/build_tables.py, then batch/check_tables.py  (8 checks)
        v
   data/tables/<wiki>/  (fact_edit, dim_user, dim_page, dim_date)
        |  analysis/run_queries.py  (DuckDB)
        v
   answers to 10 questions

   data/tables/<wiki>/fact_edit
        |  model/train.py  (Spark MLlib, runs saved in MLflow)
        v
   data/models/<wiki>/

Wikimedia live stream
        |  streaming/producer.py
        v
   Kafka topic edits-<wiki>
        |  streaming/score_stream.py  (removes repeats, uses the model)
        v
   data/live/<wiki>/scored/
        |  streaming/check_outcomes.py  (48 hours later, asks Wikipedia)
        v
   data/live/<wiki>/outcomes/  --> streaming/report.py
        |
        v
   dashboard/app.py  (http://localhost:8501)
```
Airflow runs the steps from the download to the checks. The queries are run by hand.

## How to run it
You need Docker with about 2 GB of free memory. The dump for the default wiki is about 1 GB.

```
docker compose up -d --build spark
docker compose exec spark python3 batch/download.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/load_history.py
docker compose exec spark python3 batch/count_lines.py
```

The last two commands must print the same number of lines. Then build the tables, run the queries and train the model:

```
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/build_tables.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/check_tables.py
docker compose exec spark python3 analysis/run_queries.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g model/train.py
```

### Live edits
```
docker compose up -d --build producer
docker compose up -d --build scorer
docker compose exec producer python3 streaming/check_scored.py
```
To check the predictions, start the checker. After 48 hours, look at the report:
```
docker compose up -d --build checker
docker compose exec producer python3 streaming/report.py
```
A small wiki has about one edit per minute, so wait a few minutes before you run `check_scored.py`. It checks that no edit was lost or repeated.

### Dashboard
```
docker compose up -d --build dashboard
```
Open http://localhost:8501.

### Or let Airflow run it
```
docker compose up -d --build airflow
```
Open http://localhost:8081, switch on `wiki_edit_risk`, and press Trigger. Airflow needs about 2.4 GB of memory for Docker.

To use another wiki, change `WIKI` and `WIKI_DOMAIN` in `config.py`.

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

| Table | Rows |
|---|---|
| fact_edit | 11,067,364 |
| dim_user | 195,873 |
| dim_page | 1,266,613 |
| dim_date | 9,329 |

Every edit has a matching user, page and date. Running the whole Airflow pipeline twice gave the same row counts. [Step 2](docs/step-02.md) shows what the queries found.

A broadcast join made one query about 2.1 times faster: the median went from 3.40 s to 1.62 s. [Step 4](docs/step-04.md) shows the plans and all times.

The model, tested on edits from January to November 2026:

| | Precision | Recall | F1 |
|---|---|---|---|
| Simple rule: logged out means risky | 0.260 | 0.504 | 0.343 |
| Logistic regression | 0.281 | 0.644 | 0.392 |

The model beats the rule, but only by a modest amount. [Step 5](docs/step-05.md) explains the numbers.

## Limitations
- The label in training and the tag used for live checks are defined differently. [Step 8](docs/step-08.md) measures the difference.
- About 72 of every 100 edits that the model flags are false alarms.
- Only wikis with one all-time dump file work. Large wikis are split into many files.
- `is_reverted` only finds edits undone by going back to an exact older version.
- Many edits on deleted pages have no page number.

## More
- [Step 1: load history](docs/step-01.md)
- [Step 2: build the tables](docs/step-02.md)
- [Step 3: run everything with Airflow](docs/step-03.md)
- [Step 4: make a slow join faster](docs/step-04.md)
- [Step 5: train a model](docs/step-05.md)
- [Step 6: send live edits to Kafka](docs/step-06.md)
- [Step 7: score live edits](docs/step-07.md)
- [Step 8: check the predictions](docs/step-08.md)
- [Step 9: the dashboard](docs/step-09.md)
- [Data dictionary](docs/data-dictionary.md)
