"""Turn counts of right and wrong predictions into precision, recall, F1 and accuracy.

How to use: from model.metrics import calculate_metrics
"""


def divide(top, bottom):
    # A model that flags nothing would divide by zero.
    if bottom == 0:
        return 0.0
    return top / bottom


def calculate_metrics(correct_flags, false_alarms, missed_reverts, correct_passes):
    all_edits = correct_flags + false_alarms + missed_reverts + correct_passes
    precision = divide(correct_flags, correct_flags + false_alarms)
    recall = divide(correct_flags, correct_flags + missed_reverts)
    return {
        "precision": precision,
        "recall": recall,
        # F1 is one number for both. It is low if either precision or recall is low.
        "f1": divide(2 * precision * recall, precision + recall),
        "accuracy": divide(correct_flags + correct_passes, all_edits),
    }
