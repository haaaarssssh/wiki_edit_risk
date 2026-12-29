# Step 8: was it right?

`streaming/check_outcomes.py` waits until a scored edit is 48 hours old, then asks the Wikipedia API whether it has the `mw-reverted` tag. Each edit ends up as `reverted`, `kept` or `deleted`. For deleted pages the tag is no longer visible, so those edits are left out of the results.

```
docker compose up -d --build checker
docker compose exec producer python3 streaming/report.py
```

The checker looks for work every 30 minutes, asks about 50 edits at a time, and waits 10 seconds between requests. One request a second was too fast and got a `429 Too Many Requests`. If that happens now, it stops and carries on in the next round.

## Results so far

None on live edits yet. Scoring started on 29 December 2026 and the first check is due on 31 December at 06:10 UTC. I'd wait for at least 100 reverts before trusting the numbers.

To try the code before that, I took 8,127 edits from 23 to 27 December from the API and scored them the same way. These don't count as live predictions, because the edits had already been reverted or kept when I scored them. The model didn't get to see that.

| | Precision | Recall |
|---|---|---|
| Logged-out rule | 0.177 | 0.257 |
| Model | 0.219 | 0.675 |

Precision is lower than in the step 5 test (0.281). Only 5.3% of these edits were reverted, against 11.1% in the test data, and when reverts are rarer more of the flags are wrong. The edits were 2 to 6 days old when I checked them, so a few later reverts are mixed in. Edits on pages that had already been deleted are missing.

## Two meanings of "reverted"

The model trains on a label from the dump: a later edit put the page back to an exact older version within 48 hours. The live check uses a tag that Wikipedia adds after an undo, a rollback or a manual return to an older version ([the rules](https://www.mediawiki.org/wiki/Manual:Reverts)). The tag doesn't say when the revert happened.

The dump has the tags too, so I compared the two on 392,608 edits from 2026:

| | Tag | No tag |
|---|---|---|
| Reverted within 48 hours | 40,847 | 2,888 |
| Reverted later | 6,640 | 4,601 |
| Not reverted | 375 | 337,257 |

93.4% of the edits with the training label have the tag. The other way round it's 85.3%, mostly because of reverts that came after 48 hours. That's close, but live numbers can't be compared exactly with the ones in step 5. If the laptop was off and the checks ran late, the gap gets bigger. The report shows the longest wait.
