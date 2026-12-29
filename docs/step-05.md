# Step 5: train a model

## What we built
A simple rule, a logistic regression model, and a fair comparison of the two.
Both answer the same question: will this edit be reverted within 48 hours?

## Why these tools
- **A simple rule first:** if a model cannot beat one line of logic, we do not need the model.
- **Logistic regression:** it is quick to train, and we can read what it learned. It gives each edit a score from 0 to 1.
- **Spark MLlib:** it trains on Spark tables, and we can use the same saved model on live edits later.
- **MLflow:** it remembers the settings and results of every run, so we do not lose track.

## Precision and recall
- **Precision:** of the edits we flagged, how many were really reverted? Low precision means many false alarms.
- **Recall:** of the edits that were really reverted, how many did we flag? Low recall means many missed edits.
- **F1:** one number that is high only when both are high.
- **Accuracy** is not useful here. Flagging nothing at all would be 88.9% accurate on our test data.

## How the code works
1. `batch/sql/model_edits.sql` chooses edits from 2022 and later, and splits them by time. It leaves out the last 48 hours of the dump, because those labels are not final.
2. `batch/sql/model_features.sql` turns each edit into 10 numbers.
3. `model/train.py` trains on the oldest part, and scores the two newer parts.
4. `model/evaluate.py` tries 19 thresholds, and picks the one with the best F1 on the validation data.
5. Both results go to MLflow. The model and its threshold go to `data/models/<wiki>/`.

### The three parts
| Part | Dates | Edits | Reverted | Used for |
|---|---|---|---|---|
| train | January 2022 to June 2025 | 2,426,179 | 10.00% | Learning |
| validation | July to December 2025 | 330,148 | 9.84% | Choosing the threshold |
| test | January to November 2026 | 392,608 | 11.14% | The final result |

We split by time because the real model will always score edits that are newer than its training data. A random split would let it learn from the future.

### The features
| Feature | Meaning | In a live event |
|---|---|---|
| is_logged_out | IP address or temporary account | From the user name |
| is_bot | Marked as a bot | `bot` |
| is_minor | Marked as a minor edit | `minor` |
| log_past_edits | Edits the user made before | Looked up in `dim_user` |
| is_article, is_talk_page | Kind of page | `namespace` |
| is_new_page | The edit created the page | `length` |
| log_page_size, log_bytes_added, log_bytes_removed | Size of the page and of the change | `length` |

### Why `is_logged_out` and not `is_anonymous`
In September 2025, this wiki stopped showing IP addresses and started giving logged-out people temporary accounts. After that, `is_anonymous` is almost never true. A model that learned from it would have lost its signal. Joining both into one feature solves this.

## Commands
```
docker compose up -d --build spark
docker compose exec spark /opt/spark/bin/spark-submit --master 'local[4]' --driver-memory 1g model/train.py
```
To see the runs, start the MLflow page, then open http://localhost:5000. Press Ctrl+C to stop it before you train again, because both need memory.
```
docker compose exec spark mlflow ui --backend-store-uri sqlite:///data/mlflow/mlflow.db --host 0.0.0.0 --workers 1
```

## Real results
Test data, January to November 2026. The threshold is 0.15, chosen on the validation data.

| | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|
| Simple rule: logged out means risky | 0.260 | 0.504 | 0.343 | 0.785 |
| Logistic regression | 0.281 | 0.644 | 0.392 | 0.777 |

The model is better than the rule on both precision and recall, but the gain is modest.
It finds about 64 of every 100 reverted edits. About 72 of every 100 flags are false alarms.
Its accuracy is a little lower than the rule's, which shows why accuracy is the wrong measure here.

A higher threshold gives fewer, better flags. On the test data:

| Threshold | Precision | Recall |
|---|---|---|
| 0.05 | 0.213 | 0.912 |
| 0.15 | 0.281 | 0.644 |
| 0.30 | 0.394 | 0.169 |
| 0.50 | 0.732 | 0.022 |

### What the model learned
Above 0 means more risk, and below 0 means less.

| Feature | Weight |
|---|---|
| is_bot | 0.396 |
| is_logged_out | 0.356 |
| is_minor | 0.239 |
| log_bytes_removed | 0.168 |
| log_bytes_added | 0.054 |
| log_page_size | 0.002 |
| is_talk_page | -0.095 |
| log_past_edits | -0.231 |
| is_article | -0.743 |
| is_new_page | -2.809 |

Each weight is the effect when all other features stay the same. Bots have a positive weight, but they also have very many past edits, which lowers their risk. The features use different units, so do not rank them by weight.

### Limits
- **New pages look safe, but this is partly the label.** Our label means "a later edit went back to an older version". The first version of a page has no older version. Bad new pages are deleted instead, and we do not count that as a revert.
- **The model does not read the text.** It cannot see bad words, or the edit comment.
- **Past edits will be a little old in live scoring.** `dim_user` stops at the end of the dump, so new users will look like users with 0 edits.
- **It is trained on one wiki.** Do not use it on another.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| `No module named mlflow` | The container uses the old image | `docker compose up -d --build spark` |
| `UNSUPPORTED_GENERATOR.NESTED_IN_EXPRESSIONS` | A calculation around `EXPLODE` | Use EXPLODE in one step, and calculate in the next |
| Results that are too good, such as F1 near 0.9 | Data leakage | Look for a feature that is only known later |
| Exit code 137 | Not enough memory | Stop Airflow and the MLflow page |

## Interview questions
**1. What is data leakage? Give an example.**
The model sees something in training that it will not know in real life. For example, `is_reverted` tells it the answer. In our test, adding it raised F1 from 0.39 to 0.89, which is false success.

**2. Why did you not use accuracy?**
Only about 11% of test edits were reverted. A model that never flags anything is 88.9% accurate and finds nothing.

**3. Why do you have validation data and test data?**
We use validation data to choose the threshold. If we chose it on the test data, the test result would look better than it really is.

**4. How would you choose the threshold for a real team?**
I would ask how many alerts they can check in a day, and how bad a missed edit is. Then I would pick the threshold from the table.

**5. How would you improve the model?**
I would add the edit comment and the recent history of the page. Then I would try a tree model, and compare it on the same test data.
