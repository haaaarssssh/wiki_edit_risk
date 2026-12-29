"""Read live edits from Kafka, remove repeats, score them and save them as Parquet.

How to run: docker compose up -d scorer
How to watch it: docker compose logs -f scorer
"""
import json
import pathlib

from pyspark.ml import PipelineModel
from pyspark.ml.functions import vector_to_array

import config
from batch.spark_tools import SQL_FOLDER, run_sql, start_spark


def read_unique_edits(spark):
    messages = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", config.KAFKA_SERVER)
        .option("subscribe", config.KAFKA_TOPIC)
        # Used only on the very first start. Later, the checkpoint knows where to continue.
        .option("startingOffsets", "earliest")
        # After a long stop, read in small parts, so that memory does not fill up.
        .option("maxOffsetsPerTrigger", 5000)
        .load()
    )
    messages.createOrReplaceTempView("kafka_messages")
    edits = run_sql(spark, "live_edits.sql")
    # Spark keeps ids until they are 1 hour older than the newest edit. Then it forgets
    # them, and ignores anything that old. Without a watermark, the ids would fill memory.
    edits = edits.withWatermark("event_time", "1 hour")
    return edits.dropDuplicates(["event_id", "event_time"])


def load_known_users(spark):
    spark.read.parquet(f"{config.TABLES_FOLDER}/dim_user").createOrReplaceTempView("dim_user")
    known_users = run_sql(spark, "known_users.sql").cache()
    known_users.createOrReplaceTempView("known_users")
    print(f"Known users: {known_users.count():,}")


def main():
    spark = start_spark("score_stream")
    # The default is 200 small tasks for each batch, which is far too many for few edits.
    spark.conf.set("spark.sql.shuffle.partitions", 2)

    load_known_users(spark)
    model = PipelineModel.load(f"{config.MODEL_FOLDER}/pipeline")
    settings = json.loads(pathlib.Path(f"{config.MODEL_FOLDER}/settings.json").read_text())
    results_query = (SQL_FOLDER / "live_results.sql").read_text()
    results_query = results_query.replace("{threshold}", str(settings["threshold"]))

    # This function is inside main() because Spark calls it with only these two values,
    # and it also needs the model and the query from above.
    def score_batch(edits, batch_id):
        # Save the batch in memory, because it is used three times below.
        edits.cache()
        edit_count = edits.count()
        if edit_count > 0:
            session = edits.sparkSession
            edits.createOrReplaceTempView("live_edits")
            run_sql(session, "live_model_input.sql").createOrReplaceTempView("edits_for_model")
            predictions = model.transform(run_sql(session, "model_features.sql"))
            risk = vector_to_array(predictions["probability"])[1].alias("risk_score")
            scores = predictions.select("revision_id", "is_logged_out", risk)
            scores.createOrReplaceTempView("scores")

            # After a crash, Spark runs the same batch again with the same number. It then
            # replaces the same folder, so no edit is saved twice.
            folder = f"{config.SCORED_FOLDER}/batch_id={batch_id}"
            session.sql(results_query).coalesce(1).write.mode("overwrite").parquet(folder)
            print(f"Batch {batch_id}: saved {edit_count} edits")
        edits.unpersist()

    query = (
        read_unique_edits(spark)
        .writeStream.foreachBatch(score_batch)
        .option("checkpointLocation", config.CHECKPOINT_FOLDER)
        .trigger(processingTime="30 seconds")
        .start()
    )
    query.awaitTermination()


if __name__ == "__main__":
    main()
