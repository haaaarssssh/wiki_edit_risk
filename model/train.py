"""Train a logistic regression, compare it with a simple rule, and log both in MLflow.

How to run: docker compose exec spark /opt/spark/bin/spark-submit \
            --master 'local[4]' --driver-memory 1g model/train.py
"""
import json
import pathlib

import mlflow
from pyspark.ml import Pipeline
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.functions import vector_to_array

import config
from batch.spark_tools import SQL_FOLDER, run_sql, start_spark
from model.evaluate import choose_threshold, measure_all_thresholds, print_metrics

FEATURES = [
    "is_logged_out", "is_bot", "is_minor", "log_past_edits", "is_article",
    "is_talk_page", "is_new_page", "log_page_size", "log_bytes_added", "log_bytes_removed",
]


def load_features(spark):
    spark.read.parquet(f"{config.TABLES_FOLDER}/fact_edit").createOrReplaceTempView("fact_edit")
    query = (SQL_FOLDER / "model_edits.sql").read_text()
    query = query.replace("{train_start}", config.TRAIN_START)
    query = query.replace("{validation_start}", config.VALIDATION_START)
    query = query.replace("{test_start}", config.TEST_START)
    spark.sql(query).createOrReplaceTempView("edits_for_model")
    return run_sql(spark, "model_features.sql")


def train_model(training_edits):
    # MLlib wants all features together in one list-like column, called a vector.
    assembler = VectorAssembler(inputCols=FEATURES, outputCol="features")
    regression = LogisticRegression(featuresCol="features", labelCol="label", maxIter=50)
    # A pipeline keeps both parts together, so live scoring prepares data the same way.
    return Pipeline(stages=[assembler, regression]).fit(training_edits)


def score_with_rule(edits):
    """The baseline: every edit by a logged-out person is risky, and all others are safe."""
    return edits.select("split", "label", edits["is_logged_out"].alias("score"))


def score_with_model(model, edits):
    predictions = model.transform(edits)
    # The model gives two chances: [not reverted, reverted]. We want the second one.
    risk = vector_to_array(predictions["probability"])[1].alias("score")
    return predictions.select("split", "label", risk)


def log_run(name, threshold, results):
    """Save the settings and results in MLflow, so that runs can be compared later."""
    with mlflow.start_run(run_name=name):
        mlflow.log_param("wiki", config.WIKI)
        mlflow.log_param("train_start", config.TRAIN_START)
        mlflow.log_param("validation_start", config.VALIDATION_START)
        mlflow.log_param("test_start", config.TEST_START)
        mlflow.log_param("threshold", threshold)
        for split in results:
            metrics = results[split][threshold]
            print_metrics(f"{name} ({split})", metrics)
            for metric_name in metrics:
                mlflow.log_metric(f"{split}_{metric_name}", metrics[metric_name])


def save_model(model, threshold):
    model.write().overwrite().save(f"{config.MODEL_FOLDER}/pipeline")
    settings = {"threshold": threshold, "features": FEATURES}
    settings_path = pathlib.Path(config.MODEL_FOLDER) / "settings.json"
    settings_path.write_text(json.dumps(settings, indent=2))


def main():
    pathlib.Path("data/mlflow").mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(config.MLFLOW_DATABASE)
    mlflow.set_experiment("wiki_edit_risk")

    spark = start_spark("train_model")
    edits = load_features(spark)
    edits.groupBy("split").agg({"label": "avg", "revision_id": "count"}).show()

    training_edits = edits.where("split = 'train'").cache()
    newer_edits = edits.where("split <> 'train'").cache()
    model = train_model(training_edits)

    rule_results = measure_all_thresholds(spark, score_with_rule(newer_edits))
    model_results = measure_all_thresholds(spark, score_with_model(model, newer_edits))
    threshold = choose_threshold(model_results["validation"])

    # The rule only gives 0 or 1, so any threshold between them means the same.
    log_run("simple_rule", 0.5, rule_results)
    log_run("logistic_regression", threshold, model_results)
    print(f"Threshold chosen on validation data: {threshold}")

    print("What the model learned (above 0 means more risk):")
    weights = model.stages[1].coefficients
    for position in range(len(FEATURES)):
        print(f"  {FEATURES[position]:<18} {weights[position]:.3f}")

    print("Test results for other thresholds:")
    for other_threshold in model_results["test"]:
        print_metrics(f"  {other_threshold}", model_results["test"][other_threshold])

    save_model(model, threshold)
    spark.stop()


if __name__ == "__main__":
    main()
