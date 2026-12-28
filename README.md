# Wikipedia Edit Risk

## The problem
Anyone can edit Wikipedia. Some edits are bad, and other people undo them.
This project will predict whether an edit will be undone within 48 hours.

**Status:** step 1 of 10. There is no model yet.

## Diagram
```
Wikimedia dump (.tsv.bz2)
        |  batch/download.py
        v
   data/raw/<wiki>/
        |  batch/load_history.py  (Spark, checks 78 columns, keeps edits)
        v
   data/clean/edits/<wiki>/  (Parquet, one folder per year)
```

## How to run it
You need Docker with about 2 GB of free memory. The dump for the default wiki is about 1 GB.

```
docker compose up -d
docker compose exec spark python3 batch/download.py
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g batch/load_history.py
docker compose exec spark python3 batch/count_lines.py
```

The last two commands must print the same number of lines.
To use another wiki, change `WIKI` in `config.py`.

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

## Limitations
- Only wikis with one all-time dump file work. Large wikis are split into many files.
- `is_reverted` only finds edits undone by going back to an exact older version.
- Many edits on deleted pages have no page number.

## More
- [Step 1: load history](docs/step-01.md)
- [Data dictionary](docs/data-dictionary.md)
