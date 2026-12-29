# Step 6: send live edits to Kafka

## What we built
A small program that reads Wikipedia's live stream and puts the edits of our wiki into Kafka.

```
Wikimedia live stream --> producer.py --> Kafka topic "edits-<wiki>" --> show_edits.py (later: Spark)
```

## Words to know
- **Topic:** a list of messages, stored in order. New messages go at the end.
- **Producer:** a program that adds messages.
- **Consumer:** a program that reads messages. Reading does not delete them.
- **Offset:** the position of a message in the topic: 0, 1, 2 and so on.
- **Broker:** a Kafka server. We have one. A company would have three or more, with copies of the data.
- **Partition:** a topic can be split so that several consumers share the work. We use one, because our wiki has few edits.

## Why these tools
- **Kafka** sits between Wikipedia and our scoring job. If the scoring job is off, the edits wait in Kafka for up to 7 days.
- **kafka-python** lets a Python program talk to Kafka.
- **Server-sent events** is how Wikimedia sends the stream. It is one web request that never ends, with new lines arriving all the time. Python can read it without another library.

New Kafka versions do not need Zookeeper. Kafka manages itself, which is called KRaft mode.

## How the code works
1. `streaming/wikimedia_stream.py` opens the stream, and saves our reading position in a file.
2. `streaming/producer.py` reads every event, and keeps only edits and new pages of our wiki.
3. It sends each edit to Kafka, and waits until Kafka says that it is stored.
4. Every 10 seconds it saves its position. After a restart, it asks Wikimedia for everything after that position.
5. `streaming/show_edits.py` prints what is in the topic.

### Why an edit can arrive twice
The position is saved **after** the edits are sent. If the program stops between the two, it sends some edits again.
This is called **at least once** delivery: nothing is lost, but some edits may repeat.
If we saved the position first, a crash could lose edits. A repeated edit can be removed later, but a lost one is gone.
Step 7 removes the repeats, using `meta.id`, which is different for every event.

## Commands
```
docker compose up -d --build producer
docker compose logs -f producer
docker compose exec producer python3 streaming/show_edits.py
docker compose stop producer kafka
```
The first command also starts Kafka, because the producer needs it.

## Real results
Tested on 29 December 2026.

| Test | Result |
|---|---|
| Killed the producer until Wikipedia had 4 new edits, then started it | All 4 arrived after the restart |
| Compared Kafka with Wikipedia's own list of recent changes | 9 of 9 edits, 0 missing |
| Restarted Kafka | The messages were still there |
| Moved the saved position back on purpose | 3 edits were sent twice, as expected |
| The connection stalled by itself during the test | The producer noticed, reconnected and missed nothing |
| Speed test with enwiki, for 1 minute | 90 edits sent |
| Memory | Kafka 306 to 415 MB, producer 22 MB |

The enwiki test was only about speed. We deleted its topic afterwards.
Our own wiki had about 43,000 edits in November 2026, which is about one per minute. Waiting a few minutes for an edit is normal.

## Common errors
| What you see | Cause | Fix |
|---|---|---|
| No new edits for some minutes | This wiki is small | Wait, or look at the recent changes page of the wiki |
| `Connection problem: ...` | The internet or Wikimedia had a problem | Nothing. It connects again after 5 seconds |
| `NoBrokersAvailable` | Kafka is not running | `docker compose up -d producer` starts both |
| Edits from some time ago arrive after a restart | The producer is catching up | This is correct |

## Interview questions
**1. Why put Kafka between Wikipedia and Spark?**
It separates them. Spark can stop, restart or be slow, and the edits wait in Kafka.

**2. What does "at least once" mean?**
Every message arrives, but some may arrive more than once. The reader must remove the repeats.

**3. How does the producer continue after a crash?**
It reads its saved position from a file, and sends it to Wikimedia in the `Last-Event-ID` header.

**4. Why does the producer use only one partition?**
Kafka keeps the order only inside one partition. One is enough for about one edit per minute. A busy wiki would need more.

**5. What would you change for a real company?**
I would use at least three brokers with copies of each message, send messages in batches, and add alerts when the producer falls behind.
