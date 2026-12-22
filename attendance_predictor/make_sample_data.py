"""
make_sample_data.py - (re)creates sample_data/sample_attendance.csv.

You do NOT need to run this: the CSV file is already included.
It is here so you can see how the sample dataset was made, or change it.
The five students are invented. Each list is "classes attended per week"
in a week that has 5 classes.
"""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

STUDENTS = {
    ("21CS1001", "Aarav Kumar"):  [5, 5, 4, 5, 5, 4, 5, 5, 4, 5],   # very regular
    ("21CS1002", "Diya Sharma"):  [4, 4, 4, 3, 4, 4, 4, 4, 4, 4],   # steady, just safe
    ("21CS1003", "Rohan Verma"):  [5, 5, 4, 4, 4, 3, 3, 3, 2, 2],   # getting worse
    ("21CS1004", "Sneha Reddy"):  [2, 2, 3, 3, 4, 4, 4, 5, 5, 5],   # getting better
    ("21CS1005", "Karthik Nair"): [3, 3, 3, 2, 3, 3, 3, 3, 3, 3],   # critical
}
CLASSES_PER_WEEK = 5
FIRST_DAY = date(2026, 7, 6)

rows = []
for (register_number, name), weeks in STUDENTS.items():
    total = attended = 0
    for week_number, attended_this_week in enumerate(weeks):
        total += CLASSES_PER_WEEK
        attended += attended_this_week
        rows.append({
            "register_number": register_number,
            "student_name": name,
            "record_date": FIRST_DAY + timedelta(weeks=week_number),
            "total_classes": total,
            "attended_classes": attended,
        })

out = Path(__file__).parent / "sample_data" / "sample_attendance.csv"
pd.DataFrame(rows).to_csv(out, index=False)
print(f"Wrote {len(rows)} rows to {out}")
