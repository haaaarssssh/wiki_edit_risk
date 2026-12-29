# Step 8: check the predictions

## What we built
A program that waits until each scored edit is 48 hours old, asks Wikipedia what happened to it, and saves the answer. A report then shows precision and recall.

```
scored edits --> 48 hours later --> Wikipedia API: is there an "mw-reverted" tag? --> outcomes --> report.py
```

## Why we need this
The test in step 5 used old data. Live data can be different: people, rules and bots change.
The only honest way to know is to predict first, wait, and then look at the truth.

## How the code works
1. `streaming/check_outcomes.py` runs every 30 minutes. `streaming/due_edits.sql` finds edits that are at least 48 hours old and not checked yet.
2. It asks the Wikipedia API about 50 edits at a time.
3. Each edit gets one outcome: `reverted`, `kept` or `deleted`. Deleted means that its page is gone, so we cannot see the tag.
4. Each answer is saved in its own Parquet file. If the program stops, it continues with the edits that are left.
5. `streaming/report.py` compares the outcomes with the model and with the simple rule. It uses the same `model/metrics.py` as in training.

## The two "reverted" labels are not the same
We train on a label from the history dump, and we check with a tag from Wikipedia.

| | Dump label (training) | `mw-reverted` tag (checking) |
|---|---|---|
| How it is found | A later edit brought the page back to an exact older version | The Wikipedia software saw an undo, a rollback, or a manual return to an older version |
| Time | We know the seconds, so we can use exactly 48 hours | It does not say when. A late check can include late reverts |
| Limits | | It looks back over a limited number of edits. The edit that reverts may also need approval before the tag is added |

The tag rules come from https://www.mediawiki.org/wiki/Manual:Reverts.

We measured the difference. The dump also contains the tags, so we compared both on 392,608 edits from January to November 2026:

| | Has the tag | Does not have the tag |
|---|---|---|
| **Reverted within 48 hours (our label)** | 40,847 | 2,888 |
| **Reverted later (dump)** | 6,640 | 4,601 |
| **Not reverted (dump)** | 375 | 337,257 |

- 93.4% of the edits with our label also have the tag.
- 85.3% of the edits with the tag have our label. Most of the others were reverted after 48 hours.

So the two agree most of the time, but not always. Live precision and recall cannot be compared exactly with step 5. Checking soon after 48 hours makes the difference smaller.

## Commands
```
docker compose up -d --build checker
docker compose logs -f checker
docker compose exec producer python3 streaming/report.py
```

## Real results

### Live edits
Not ready yet. The first live edit was scored on 29 December 2026, so its first check is due on 31 December 2026 at 06:10 UTC.

### Rehearsal on recent edits
To test the code before that, we took 8,127 real edits from 23 to 27 December 2026 from the Wikipedia API. We scored them with the same SQL files and the same model.
**These are not live predictions**, because we scored them after the reverts had happened. The model did not use that information.

| | Precision | Recall |
|---|---|---|
| Simple rule | 0.177 | 0.257 |
| Model | 0.219 | 0.675 |

- The model found 289 of the 428 reverted edits. The simple rule found 110.
- Precision is lower than in step 5 (0.281). In these days only 5.3% of edits were reverted, compared with 11.1% in the step 5 test. When reverts are rare, more of the flags are false alarms.
- The checks came 2 to 6 days after the edits, so some later reverts are included.
- The list from Wikipedia does not include edits on pages that were already deleted.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| `No checked edits yet` | No edit is 48 hours old | Wait. The report shows the first date |
| `HTTP Error 429: Too Many Requests` | We asked Wikipedia too quickly | Nothing. The program stops, and continues in 30 minutes |
| Recall looks strange with few edits | Only a few reverts so far | Wait until there are at least 100 reverts |
| Longest time is much more than 48 hours | The laptop was off | The result includes late reverts. Say so when you show it |

## Interview questions
**1. Why wait 48 hours?**
The label is "reverted within 48 hours". If we check after 1 hour, a bad edit may not be reverted yet, and we would count a correct flag as a false alarm.

**2. Is live precision directly comparable with test precision?**
Not exactly. The labels are defined in different ways, and the share of reverted edits changes over time.

**3. What do you do with deleted edits?**
We leave them out and show their number. We cannot see the tag, so any guess would be invented.

**4. What would you do if live results became much worse?**
First check that the features still arrive correctly. Then look at whether the edits have changed. This is called data drift. Then train again on newer data.

**5. What is a feedback loop, and do we have one?**
It happens when predictions change what they predict. If editors saw our scores, they might revert flagged edits more often, and the model would look better than it is. Nobody acts on our scores, so we do not have this problem.
