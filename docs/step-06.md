# Step 6: live edits into Kafka

Wikimedia streams every change on all its wikis over one long HTTP connection. `streaming/producer.py` reads it, keeps the edits and new pages from our wiki, and writes them to a Kafka topic.

Kafka is there so the scoring job can stop or restart without losing anything. Edits wait in the topic for up to 7 days. It's a single broker in KRaft mode, so there's no Zookeeper, and one partition is plenty for about one edit a minute.

```
docker compose up -d --build producer
docker compose logs -f producer
docker compose exec producer python3 streaming/show_edits.py
```

Starting the producer also starts Kafka. `show_edits.py` prints what's in the topic.

## Restarts

Every 10 seconds the producer saves its place in the stream, and after a restart it asks Wikimedia for everything since then.

The place is saved after the edits are sent. If the producer dies in between, it sends a few edits twice. The other way round, it would lose them. Repeats can be removed later (step 7 does that using `meta.id`), but a lost edit is gone.

What I tried on 29 December 2026:

- Killed the producer until the wiki had 4 new edits, then started it. All 4 arrived.
- Compared the topic with Wikipedia's own list of recent changes. 9 of 9 edits were there.
- Restarted Kafka. The messages were still there.
- Moved the saved place back by hand. 3 edits were sent twice, as expected.
- Pointed it at English Wikipedia for a minute, just for speed. It sent 90 edits.

The connection also stalled once by itself during the testing. After the 60-second timeout the producer reconnected and caught up.

If nothing arrives for a few minutes, the wiki is probably just quiet. `Connection problem` in the log is fine too, since it tries again after 5 seconds.
