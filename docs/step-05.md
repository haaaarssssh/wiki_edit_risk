# Step 5: the model

The model is a logistic regression in Spark MLlib. The thing to beat is a one-line rule: if the editor is logged out, call the edit risky.

Results on edits from January to November 2026:

| | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|
| Logged-out rule | 0.260 | 0.504 | 0.343 | 0.785 |
| Model | 0.281 | 0.644 | 0.392 | 0.777 |

Precision is the share of flagged edits that really were reverted. Recall is the share of reverted edits that got flagged. Accuracy is only in the table to show why I don't use it: flagging nothing at all would score 88.9%.

So the model wins, but most of the gain is in recall, and about 72 of every 100 flags are still wrong.

## Splitting by time

| Part | Dates | Edits | Reverted |
|---|---|---|---|
| train | January 2022 to June 2025 | 2,426,179 | 10.00% |
| validation | July to December 2025 | 330,148 | 9.84% |
| test | January to November 2026 | 392,608 | 11.14% |

A live edit is always newer than the training data, so the test set is too. The last 48 hours of the dump are left out because those edits could still be reverted.

The threshold (0.15) is the one with the best F1 on the validation data. Moving it trades one kind of mistake for the other. On the test data:

| Threshold | Precision | Recall |
|---|---|---|
| 0.05 | 0.213 | 0.912 |
| 0.15 | 0.281 | 0.644 |
| 0.30 | 0.394 | 0.169 |
| 0.50 | 0.732 | 0.022 |

## Features

There are ten, all known at the moment of the edit: whether the user is logged out, a bot, or marked the edit as minor, how many edits they made before, the kind of page, whether the page is new, its size, and the bytes added or removed. They're in `batch/sql/model_features.sql`.

In September 2025 this wiki replaced IP addresses with temporary accounts, and `is_anonymous` became almost always false. A model trained on that column would have lost one of its best signals, so `is_logged_out` covers both.

As a test I added `is_reverted` to a copy of the code. F1 jumped from 0.39 to 0.89. If a result ever looks that good, suspect leakage first.

## What it learned

Weights above 0 mean more risk:

| | |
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

Bots look risky here, but they also have a huge number of past edits, which pulls their score back down. The features use different units, so the weights can't be ranked against each other.

New pages look very safe, and that's partly an artefact. A page's first version has nothing older to go back to, so it can't be reverted in the way the label counts. Bad new pages get deleted instead.

The model never sees the text or the edit comment. That, and the recent history of the page (see [step 2](step-02.md)), is what I'd try next.

## Looking at the runs

```
docker compose exec spark mlflow ui --backend-store-uri sqlite:///data/mlflow/mlflow.db --host 0.0.0.0 --workers 1
```

Then open http://localhost:5000. Stop it with Ctrl+C before training again, because both need memory.
