"""
test_predictor.py - checks that the maths in predictor.py is correct.

Run it with:   python test_predictor.py
It prints "All tests passed" when everything is right.
"""

from predictor import (
    attendance_percentage,
    attendance_status,
    classes_can_miss,
    classes_needed_for_75,
    generate_suggestions,
    predict_attendance,
)


def run_tests():
    # Percentage
    assert attendance_percentage(100, 80) == 80
    assert attendance_percentage(0, 0) == 0

    # Status: 75% and above is safe
    assert attendance_status(75) == "safe"
    assert attendance_status(74.9) == "shortage"
    assert attendance_status(60) == "critical"

    # Classes needed to reach 75%: 60 of 100 -> (60 + 60) / (100 + 60) = 75%
    assert classes_needed_for_75(100, 60) == 60
    assert classes_needed_for_75(40, 29) == 4
    assert classes_needed_for_75(100, 75) == 0
    assert classes_needed_for_75(100, 90) == 0

    # Classes that can be missed: 90 of 100 -> 90 / 120 = 75%
    assert classes_can_miss(100, 90) == 20
    assert classes_can_miss(100, 75) == 0
    assert classes_can_miss(100, 60) == 0

    # One entry: the current rate is used
    p = predict_attendance([{"total_classes": 50, "attended_classes": 40}], 50)
    assert p["method"] == "current-rate"
    assert abs(p["predicted_percentage"] - 80) < 1e-6

    # Several entries: linear regression. The student attends every new class (slope 1).
    p = predict_attendance(
        [
            {"total_classes": 20, "attended_classes": 10},
            {"total_classes": 30, "attended_classes": 20},
            {"total_classes": 40, "attended_classes": 30},
        ],
        40,
    )
    assert p["method"] == "linear-regression"
    assert p["trend"] == "improving"
    assert abs(p["predicted_percentage"] - 87.5) < 1e-6

    # Identical total-class counts have no regression slope.
    p = predict_attendance(
        [
            {"total_classes": 40, "attended_classes": 20},
            {"total_classes": 40, "attended_classes": 30},
        ],
        20,
    )
    assert p["rate"] == 0

    # No entries: no prediction
    assert predict_attendance([], 20) is None

    # Suggestions always return at least one tip
    assert len(generate_suggestions(100, 60, None)) > 0

    print("All tests passed")


if __name__ == "__main__":
    run_tests()
