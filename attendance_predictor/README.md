# AI-Based Student Attendance Predictor (Python)

A mini project that calculates a student's attendance percentage, predicts
future attendance with Machine Learning, and helps the student stay at or
above **75%**.

| Technology   | Used for                                   |
| ------------ | ------------------------------------------ |
| Python       | The whole project                          |
| Streamlit    | The screens you see in the browser         |
| Pandas       | Tables of attendance data                  |
| Python stdlib| The prediction model (least-squares regression) |
| Matplotlib   | Graphs and charts                          |
| SQLite       | The database (one file: `attendance.db`)   |

## How to run

You need **Python 3.9 or newer**. Open a terminal (Command Prompt on Windows)
inside this folder and run these commands one by one.

**1. (Recommended) create a virtual environment**

Windows:

```
python -m venv venv
venv\Scripts\activate
```

macOS / Linux:

```
python3 -m venv venv
source venv/bin/activate
```

**2. Install the libraries**

```
pip install -r requirements.txt
```

**3. Start the app**

```
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. To stop the app press `Ctrl + C`
in the terminal.

**4. (Optional) check the maths**

```
python test_predictor.py
```

It prints `All tests passed`.

## Try it quickly with the sample data

On the first screen click **Load sample data**. Five invented students are
created, each with ten weeks of attendance. Log in with any of them:

| Register number | Password     | Pattern        |
| --------------- | ------------ | -------------- |
| 21CS1001        | `student123` | Very regular   |
| 21CS1002        | `student123` | Just safe      |
| 21CS1003        | `student123` | Getting worse  |
| 21CS1004        | `student123` | Getting better |
| 21CS1005        | `student123` | Critical       |

Or open the **Register** tab and create your own account.

## Using the app

1. **Register / Login** with your name, register number and a password.
2. **Add Attendance**: enter the *total classes conducted so far* and the
   *classes attended so far*. Absent classes and the percentage are calculated
   automatically. Add a new entry every week or so; the more entries you have,
   the better the prediction.
3. **Dashboard**: shows total, attended and absent classes, the percentage, the
   AI prediction, the status, a shortage warning, graphs and suggestions.
4. **History**: see, download or delete your entries.

## Files in this folder

| File                               | What it does                                                    |
| ---------------------------------- | --------------------------------------------------------------- |
| `app.py`                           | The Streamlit screens: login, dashboard, add attendance, history |
| `database.py`                      | Creates the SQLite database and saves / reads data              |
| `predictor.py`                     | Attendance maths, the Machine Learning prediction, suggestions  |
| `charts.py`                        | Draws the three Matplotlib charts                               |
| `sample_data/sample_attendance.csv`| The sample dataset (5 invented students, 50 rows)               |
| `make_sample_data.py`              | Shows how the sample dataset was created (optional)             |
| `test_predictor.py`                | Checks that the maths is correct                                |
| `requirements.txt`                 | The list of libraries to install                                |
| `.streamlit/config.toml`           | The blue and white colour theme                                 |

`attendance.db` appears after the first run. Delete it to start with an empty
database.

## The code explained for beginners

### 1. The database (`database.py`)

SQLite keeps everything in one file, so nothing needs to be installed or set up.
There are two tables:

- `students`: name, register number and the password.
- `attendance`: date, total classes, attended classes, and which student it
  belongs to.

Passwords are never saved as plain text. `hash_password()` turns the password
into a scrambled value (a *hash*). At login the typed password is scrambled the
same way and the two scrambled values are compared.

### 2. The maths (`predictor.py`)

- **Percentage** = attended ÷ total × 100
  Example: 36 of 50 → 72%.
- **Status**: 75% or more is *Safe*, 65% to below 75% is *Shortage*, below 65% is
  *Critical*.
- **Classes needed to reach 75%**: if you attend the next `x` classes without a
  break, you need `(attended + x) / (total + x) ≥ 0.75`. Solving this gives
  `x = 3 × total − 4 × attended`.
  Example: 60 of 100 → 3×100 − 4×60 = 60 classes.
- **Classes you can miss**: `attended ÷ 0.75 − total`, rounded down.
  Example: 90 of 100 → 120 − 100 = 20 classes.

### 3. The Machine Learning prediction (`predictor.py`)

The model uses **least-squares linear regression**. Linear regression draws the
straight line that best fits a set of points.

- Each attendance entry is one point: X = total classes, Y = attended classes.
- The least-squares formula finds the best line through those points.
- The **slope** of that line is your attendance *rate*. A slope of 0.8 means you
  attend about 8 of every 10 new classes.
- To predict, the app assumes you keep that rate for the upcoming classes:

```
predicted attended   = attended now + rate × upcoming classes
predicted percentage = predicted attended ÷ (total now + upcoming classes) × 100
```

If the learned rate is higher than your overall average, the trend is
*improving*; if it is lower, *declining*; otherwise *steady*.

With only one entry there is no line to draw, so the current rate is used.

Keep in mind that this is a simple model trained on a few points. It shows where
you are heading if nothing changes; it is not a guarantee.

### 4. The suggestions (`predictor.py`)

`generate_suggestions()` uses simple if/else rules that look at your status,
the classes you need and the prediction result, and builds a list of tips.

### 5. The charts (`charts.py`)

- **Trend chart**: your percentage over time, the red 75% line and a dashed
  line to the predicted point.
- **Donut chart**: attended against absent classes.
- **Bar chart**: classes attended and missed between one entry and the next.

### 6. The screens (`app.py`)

Streamlit re-runs `app.py` from top to bottom after every click.
`st.session_state["student"]` remembers who is logged in between runs. The
sidebar menu decides which page function is called: `dashboard_page`,
`add_attendance_page`, `history_page` or `about_page`.

## Common problems

- **`streamlit` is not recognized**: run `python -m streamlit run app.py`.
- **`ModuleNotFoundError`**: run `pip install -r requirements.txt` again, with
  the virtual environment activated.
- **Port already in use**: run `streamlit run app.py --server.port 8502`.
