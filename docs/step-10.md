# Step 10: tests, GitHub Actions and the final README

## What we built
- 16 small tests in `tests/`. They need no download, no Kafka and no Wikipedia.
- A workflow in `.github/workflows/tests.yml`. It runs the tests on GitHub after every push.
- A README that a new person can follow from an empty folder.

## Why these tools
**pytest** finds and runs all tests with one command. When a test fails, it shows the expected value and the real one.
**GitHub Actions** is part of GitHub, so we need no extra server. It starts with a clean computer each time. This finds problems such as a file that exists only on your own computer.

## What the tests protect
| File | What would go wrong without it |
|---|---|
| `test_pipeline.py` | The 48-hour label is wrong, a second run doubles the rows, or a line with extra columns is accepted |
| `test_model.py` | Precision is calculated wrongly, or facts from the future reach the model |
| `test_live_features.py` | The model sees different numbers live than it saw in training |
| `test_producer.py` | An edit is lost when Kafka stops |
| `test_outcomes.py` | Edits are checked too early, or deleted edits are counted as correct |

## How the code works
1. `tests/small_history.py` makes a dump with only four lines. The real load job then reads it.
2. `use_temporary_folders` changes the paths in `config.py` during one test. This keeps your real tables safe.
3. `assert` means "this must be true". If it is false, the test fails.
4. `monkeypatch` replaces something during one test, and puts it back afterwards. We use it to pretend that Kafka is down.
5. `tests/conftest.py` gives Spark only two cores and little memory.

### How GitHub runs the tests
GitHub reads `tests.yml`, gets the code, builds our Docker image and runs pytest inside it. The image and the command are the same as on your computer.

## Commands
```
docker compose up -d --build spark
docker compose exec spark python3 -m pytest
docker compose exec spark python3 -m pytest tests/test_producer.py
```
The last command runs one file, which is faster.

## Real results
Tested on 29 December 2026: 16 tests passed in 32 seconds.

A test is only useful if it can fail. We put seven mistakes into temporary copies of the code, one at a time:

| Mistake | Found by |
|---|---|
| Save the position before the edit is sent | `test_position_is_saved_after_the_edit_is_sent` and one more |
| Check edits after 40 hours, not 48 | `test_edits_are_checked_once_and_not_before_48_hours` |
| Count deleted edits in the live results | `test_live_results_are_counted_correctly` |
| Use 72 hours for the label | `test_dump_becomes_correct_tables` |
| Count the edit itself as a past edit | `test_dump_becomes_correct_tables` |
| Keep the last 48 hours of the dump | `test_split_by_time_and_leave_out_the_last_48_hours` |
| Do not recognise IP addresses | `test_people_who_are_not_logged_in` |

README_TEST

### What the tests do not cover
- The real Kafka connection, and the removal of repeated messages. `streaming/check_scored.py` checks these on real data.
- The Airflow DAG and the look of the dashboard. We checked both by hand.
- Whether the model is good. Tests check the code. Precision and recall check the model.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| `No module named pytest` | The container uses the old image | `docker compose up -d --build spark` |
| `No module named pyspark` | The container was started before this step | `docker compose up -d --build spark` |
| Tests pass at home but fail on GitHub | A file is not committed | Look at `git status` |
| The badge in the README shows no status | The workflow has not run yet | Push, then open the Actions tab |

## Interview questions
**1. Why run the tests in Docker on GitHub?**
Then your computer and GitHub use the same versions of Spark, Java and Python.

**2. Why do the tests use made-up data?**
It is small, it never changes, and we know the right answer. The real dump is 1 GB and changes every month.

**3. What does `monkeypatch` do?**
It replaces a function or a setting during one test. We use it to test a Kafka failure without Kafka.

**4. How do you know that the tests are useful?**
We broke the code on purpose in seven ways, and a test failed each time.

**5. All tests pass. Is the model good?**
We do not know from the tests. They show that the code follows our rules. Only precision and recall on new edits show how good the model is.
