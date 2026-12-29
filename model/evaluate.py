"""Score helpers: count outcomes, choose a threshold and print results.

How to use: from model.evaluate import measure_all_thresholds, choose_threshold
"""
from batch.spark_tools import run_sql
from model.metrics import calculate_metrics


def measure_all_thresholds(spark, scored_edits):
    """Return metrics as results[split][threshold]."""
    scored_edits.createOrReplaceTempView("scored_edits")
    results = {"validation": {}, "test": {}}
    for row in run_sql(spark, "count_outcomes.sql").collect():
        metrics = calculate_metrics(
            row["correct_flags"],
            row["false_alarms"],
            row["missed_reverts"],
            row["correct_passes"],
        )
        results[row["split"]][float(row["threshold"])] = metrics
    return results


def choose_threshold(validation_results):
    """Pick the threshold with the best F1. Use validation data only, never test data."""
    best_threshold = None
    best_f1 = -1.0
    for threshold in validation_results:
        f1 = validation_results[threshold]["f1"]
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    return best_threshold


def print_metrics(name, metrics):
    print(
        f"{name:<32} precision {metrics['precision']:.3f}  recall {metrics['recall']:.3f}"
        f"  F1 {metrics['f1']:.3f}  accuracy {metrics['accuracy']:.3f}"
    )
