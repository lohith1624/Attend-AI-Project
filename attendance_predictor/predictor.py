"""
predictor.py - the "brain" of the project.

It contains:
    1. simple attendance maths (percentage, classes needed, classes you can miss)
    2. the Machine Learning prediction (least-squares linear regression)
    3. the suggestions shown to the student

Nothing here touches the screen or the database, so it is easy to test.
"""

import math

REQUIRED_PERCENTAGE = 75.0   # the minimum attendance a student must keep
CRITICAL_PERCENTAGE = 65.0   # below this the situation is serious


# ------------------------------------------------------------- simple maths

def attendance_percentage(total_classes, attended_classes):
    """percentage = attended / total x 100"""
    if total_classes <= 0:
        return 0.0
    return attended_classes / total_classes * 100


def attendance_status(percentage):
    """'safe' (75% or more), 'shortage' (65% to below 75%) or 'critical' (below 65%)."""
    if percentage >= REQUIRED_PERCENTAGE:
        return "safe"
    if percentage >= CRITICAL_PERCENTAGE:
        return "shortage"
    return "critical"


def classes_needed_for_75(total_classes, attended_classes):
    """
    How many classes IN A ROW must be attended to reach 75%?

    If x more classes are attended:  (attended + x) / (total + x) >= 0.75
    Solving for x gives:             x >= 3 * total - 4 * attended
    """
    needed = 3 * total_classes - 4 * attended_classes
    return max(0, math.ceil(needed))


def classes_can_miss(total_classes, attended_classes):
    """
    How many classes can be missed while staying at 75% or more?

    If x more classes are missed:  attended / (total + x) >= 0.75
    Solving for x gives:           x <= attended / 0.75 - total
    """
    can_miss = math.floor(attended_classes / 0.75 - total_classes + 1e-9)
    return max(0, can_miss)


# ------------------------------------------------------ machine learning part

def predict_attendance(records, upcoming_classes):
    """
    Predict the attendance percentage after `upcoming_classes` more classes.

    `records` is a list of dictionaries, oldest first, for example:
        [{"total_classes": 20, "attended_classes": 15}, ...]

    How it works:
      * With 2 or more entries we fit a least-squares line.
        Input (X): total classes conducted
        Output (y): classes attended
        The slope is the student's recent attendance RATE: a slope of 0.8 means
        "attends 8 of every 10 new classes".
      * With only 1 entry there is no trend to learn, so the current rate is used.

    Returns a dictionary with the result, or None when there are no entries.
    """
    if len(records) == 0:
        return None

    last = records[-1]
    total = last["total_classes"]
    attended = last["attended_classes"]
    current_rate = attended / total if total > 0 else 0.0

    if len(records) >= 2:
        totals = [r["total_classes"] for r in records]
        attended_values = [r["attended_classes"] for r in records]
        mean_total = sum(totals) / len(totals)
        mean_attended = sum(attended_values) / len(attended_values)
        variance = sum((total - mean_total) ** 2 for total in totals)
        covariance = sum(
            (total - mean_total) * (attended - mean_attended)
            for total, attended in zip(totals, attended_values)
        )
        rate = covariance / variance if variance else 0.0
        method = "linear-regression"
    else:
        rate = current_rate
        method = "current-rate"

    # Nobody can attend less than 0% or more than 100% of the new classes.
    rate = min(1.0, max(0.0, rate))

    predicted_attended = attended + rate * upcoming_classes
    predicted_total = total + upcoming_classes
    predicted_percentage = attendance_percentage(predicted_total, predicted_attended)

    # Compare the learned rate with the overall rate to describe the trend.
    if rate > current_rate + 0.02:
        trend = "improving"
    elif rate < current_rate - 0.02:
        trend = "declining"
    else:
        trend = "steady"

    return {
        "method": method,
        "rate": rate,
        "trend": trend,
        "upcoming_classes": upcoming_classes,
        "predicted_total": predicted_total,
        "predicted_attended": predicted_attended,
        "predicted_percentage": predicted_percentage,
        "predicted_status": attendance_status(predicted_percentage),
    }


# ---------------------------------------------------------------- suggestions

def generate_suggestions(total_classes, attended_classes, prediction):
    """
    Build a list of tips from the student's numbers and the ML prediction.
    These are rules written by hand that react to the prediction result.
    """
    percentage = attendance_percentage(total_classes, attended_classes)
    status = attendance_status(percentage)
    needed = classes_needed_for_75(total_classes, attended_classes)
    can_miss = classes_can_miss(total_classes, attended_classes)
    tips = []

    if status == "safe":
        if can_miss == 0:
            tips.append("You are exactly on the 75% line. Missing even one class will cause a shortage.")
        else:
            tips.append(f"You are safe. You can miss up to {can_miss} class(es) and still stay at 75%.")
    elif status == "shortage":
        tips.append(f"Attend the next {needed} class(es) without a break to get back to 75%.")
        tips.append("Avoid optional leave until you are above 75% again.")
    else:
        tips.append(f"Critical shortage: you need {needed} classes in a row to reach 75%.")
        tips.append("Meet your class advisor now and ask about condonation or extra classes.")

    if prediction is not None:
        predicted = prediction["predicted_percentage"]
        upcoming = prediction["upcoming_classes"]
        if prediction["trend"] == "declining":
            tips.append("Your recent attendance is lower than your overall average. Find out what changed and fix it early.")
        elif prediction["trend"] == "improving":
            tips.append("Your recent attendance is better than your overall average. Keep this routine going.")

        if status == "safe" and predicted < REQUIRED_PERCENTAGE:
            tips.append(f"Warning: at your recent pace you are predicted to drop to {predicted:.1f}% after {upcoming} more classes.")
        elif status != "safe" and predicted >= REQUIRED_PERCENTAGE:
            tips.append(f"Good news: at your recent pace you are predicted to reach {predicted:.1f}% after {upcoming} more classes.")
        elif status != "safe":
            tips.append(f"At your recent pace you will still be at {predicted:.1f}% after {upcoming} more classes, so you must attend more often than now.")

    tips.append("Set a daily alarm for your first class and plan medical or personal leave in advance.")
    return tips
