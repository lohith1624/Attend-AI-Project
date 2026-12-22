"""
database.py - everything that talks to the SQLite database.

SQLite stores the whole database in ONE file (attendance.db) that is created
automatically next to this file the first time the app runs.

Two tables are used:
    students    - one row per registered student (login details)
    attendance  - one row per attendance entry a student saves
"""

import hashlib
import os
import sqlite3
from pathlib import Path

import pandas as pd

# The database file. Set the ATTENDANCE_DB environment variable to use another file.
DB_PATH = Path(os.environ.get("ATTENDANCE_DB", Path(__file__).parent / "attendance.db"))


def get_connection():
    """Open a connection to the database file."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # lets us read columns by name: row["name"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the tables if they do not exist yet. Safe to call many times."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                register_number TEXT NOT NULL UNIQUE,
                password_hash   TEXT NOT NULL,
                salt            TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS attendance (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id       INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
                record_date      TEXT NOT NULL,
                total_classes    INTEGER NOT NULL,
                attended_classes INTEGER NOT NULL,
                UNIQUE (student_id, total_classes)
            )
            """
        )


# ---------------------------------------------------------------- passwords

def hash_password(password, salt=None):
    """
    Never store a password as plain text. We store a "hash" instead:
    a scrambled version that cannot be turned back into the password.
    The salt is a random value that makes every hash different.
    """
    if salt is None:
        salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 100_000)
    return digest.hex(), salt


# ----------------------------------------------------------------- students

def clean_register_number(register_number):
    """'21cs1001 ' and '21CS1001' should be the same student."""
    return register_number.strip().upper()


def register_student(name, register_number, password):
    """Create a new student. Returns (True, message) or (False, reason)."""
    name = name.strip()
    register_number = clean_register_number(register_number)

    if not name or not register_number or not password:
        return False, "Please fill in your name, register number and password."
    if len(password) < 6:
        return False, "The password must have at least 6 characters."

    password_hash, salt = hash_password(password)
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO students (name, register_number, password_hash, salt) VALUES (?, ?, ?, ?)",
                (name, register_number, password_hash, salt),
            )
    except sqlite3.IntegrityError:
        return False, "This register number is already registered. Please log in."
    return True, "Registration successful. You can log in now."


def login_student(register_number, password):
    """Return the student as a dictionary when the login is correct, else None."""
    register_number = clean_register_number(register_number)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM students WHERE register_number = ?", (register_number,)
        ).fetchone()
    if row is None:
        return None
    password_hash, _ = hash_password(password, row["salt"])
    if password_hash != row["password_hash"]:
        return None
    return {"id": row["id"], "name": row["name"], "register_number": row["register_number"]}


# --------------------------------------------------------------- attendance

def add_record(student_id, record_date, total_classes, attended_classes):
    """
    Save one attendance entry.
    Both numbers are running totals "so far", for example 40 conducted, 31 attended.
    Returns (True, message) or (False, reason).
    """
    total_classes = int(total_classes)
    attended_classes = int(attended_classes)

    if total_classes <= 0:
        return False, "Total classes must be more than 0."
    if attended_classes < 0:
        return False, "Attended classes cannot be negative."
    if attended_classes > total_classes:
        return False, "Attended classes cannot be more than total classes."

    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO attendance (student_id, record_date, total_classes, attended_classes) "
                "VALUES (?, ?, ?, ?)",
                (student_id, str(record_date), total_classes, attended_classes),
            )
    except sqlite3.IntegrityError:
        return False, f"You already have an entry for {total_classes} total classes."
    return True, "Attendance saved."


def get_records(student_id):
    """All entries of one student as a pandas DataFrame, oldest first."""
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT id, record_date, total_classes, attended_classes "
            "FROM attendance WHERE student_id = ? ORDER BY total_classes",
            conn,
            params=(student_id,),
        )
    # Pandas makes new columns easy: absent and percentage are calculated here.
    df["absent_classes"] = df["total_classes"] - df["attended_classes"]
    df["percentage"] = (df["attended_classes"] / df["total_classes"] * 100).round(2)
    return df


def delete_record(record_id, student_id):
    """Delete one entry. The student_id check stops deleting someone else's entry."""
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM attendance WHERE id = ? AND student_id = ?", (int(record_id), student_id)
        )


# -------------------------------------------------------------- sample data

SAMPLE_PASSWORD = "student123"


def load_sample_data(csv_path):
    """
    Read sample_data/sample_attendance.csv and create the demo students with
    their entries. Every demo student gets the password 'student123'.
    Returns the number of entries added.
    """
    df = pd.read_csv(csv_path)
    added = 0
    for (register_number, name), rows in df.groupby(["register_number", "student_name"]):
        register_student(name, register_number, SAMPLE_PASSWORD)  # ignored if it exists
        student = login_student(register_number, SAMPLE_PASSWORD)
        if student is None:  # a real student already uses this register number
            continue
        for row in rows.itertuples():
            ok, _ = add_record(student["id"], row.record_date, row.total_classes, row.attended_classes)
            added += int(ok)
    return added
