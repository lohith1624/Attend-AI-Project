"""
app.py - the Streamlit user interface (the screens you see in the browser).

Run the project with:   streamlit run app.py

How Streamlit works: every time you click or type something, this whole file
runs again from top to bottom and redraws the page. Values that must survive
between runs (such as "who is logged in") are kept in st.session_state.
"""

from datetime import date
from html import escape
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

import charts
import database as db
from predictor import (
    REQUIRED_PERCENTAGE,
    attendance_percentage,
    attendance_status,
    classes_can_miss,
    classes_needed_for_75,
    generate_suggestions,
    predict_attendance,
)

SAMPLE_CSV = Path(__file__).parent / "sample_data" / "sample_attendance.csv"

st.set_page_config(page_title="AI Attendance Predictor", page_icon="🎓", layout="wide")
db.init_db()  # make sure the database tables exist

# A little CSS for the blue and white card look.
st.markdown(
    """
    <style>
      .stApp { background: #f5f7fb; }
      .block-container { max-width: 1440px; padding: 2rem 2.5rem 3rem; }
      [data-testid="stHeader"] { background: rgba(245, 247, 251, 0.88); }
      [data-testid="stSidebar"] {
          background: linear-gradient(180deg, #101c34 0%, #172b4d 100%);
          border-right: 1px solid rgba(255,255,255,0.08);
      }
      [data-testid="stSidebar"] * { color: #e2e8f0; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] strong { color: #ffffff; }
      [data-testid="stSidebar"] [data-testid="stRadio"] label { color: #dbeafe; }
      [data-testid="stSidebar"] [data-testid="stRadio"] > div { gap: 0.3rem; }
      [data-testid="stSidebar"] button {
          border: 1px solid rgba(255,255,255,0.18);
          background: rgba(255,255,255,0.08);
          color: #ffffff;
      }
      [data-testid="stSidebar"] button:hover { border-color: #93c5fd; color: #ffffff; }
      [data-testid="stMetric"] {
          background: #ffffff; border: 1px solid #e4eaf3; border-radius: 16px;
          padding: 18px 20px; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
          min-height: 112px;
      }
      .banner {
          position: relative; overflow: hidden;
          background: linear-gradient(115deg, #10274a 0%, #17458a 60%, #2563eb 100%);
          color: #ffffff; border-radius: 20px; padding: 28px 32px; margin-bottom: 24px;
          box-shadow: 0 12px 30px rgba(23, 69, 138, 0.16);
      }
      .banner:after {
          content: ""; position: absolute; width: 240px; height: 240px; right: 7%; top: -150px;
          border: 1px solid rgba(255,255,255,0.16); border-radius: 50%;
          box-shadow: 0 0 0 28px rgba(255,255,255,0.04), 0 0 0 58px rgba(255,255,255,0.035);
          pointer-events: none;
      }
      .banner h1 { position: relative; z-index: 1; color: #ffffff; margin: 0; font-size: 1.8rem; letter-spacing: -0.035em; }
      .banner p { position: relative; z-index: 1; margin: 8px 0 0 0; color: #dbeafe; opacity: 0.95; }
      h2, h3 { letter-spacing: -0.025em; }
      [data-testid="stMetricLabel"] { color: #64748b; font-weight: 600; }
      [data-testid="stMetricValue"] { color: #10274a; font-weight: 750; }
      [data-testid="stMetricDelta"] { font-weight: 600; }
      div[data-testid="stVerticalBlock"] > div:has(> [data-testid="stPlotlyChart"]),
      [data-testid="stDataFrame"] { border-radius: 14px; }
      .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
          border-radius: 10px; font-weight: 650; transition: all 140ms ease;
      }
      .stButton > button[kind="primary"], .stFormSubmitButton > button[kind="primary"] {
          box-shadow: 0 4px 10px rgba(29, 78, 216, 0.18);
      }
      div[data-baseweb="input"] > div, div[data-baseweb="select"] > div {
          border-radius: 10px; border-color: #dbe3ee;
      }
      [data-testid="stTabs"] button { font-weight: 650; }
      [data-testid="stAlert"] { border-radius: 12px; }
      .status { border-radius: 13px; padding: 15px 18px; font-weight: 650; margin: 8px 0 18px 0; }
      .status.safe { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
      .status.shortage { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
      .status.critical { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
      @media (max-width: 700px) {
          .block-container { padding: 1.25rem 1rem 2rem; }
          .banner { padding: 22px 20px; border-radius: 16px; }
          .banner h1 { font-size: 1.45rem; }
          [data-testid="stMetric"] { padding: 14px; min-height: 96px; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

STATUS_LABELS = {"safe": "Safe", "shortage": "Shortage", "critical": "Critical shortage"}


def banner(title, subtitle):
    st.markdown(
        f'<div class="banner"><h1>{escape(str(title))}</h1>'
        f'<p>{escape(str(subtitle))}</p></div>',
        unsafe_allow_html=True,
    )


def show_figure(fig):
    """Show a Matplotlib figure, then close it so memory is not wasted."""
    st.pyplot(fig)
    plt.close(fig)


# ===================================================== login and registration

def login_page():
    banner("🎓 AI Attendance Predictor",
           "Track your attendance, predict where it is heading and stay above 75%.")

    left, right = st.columns([3, 2])
    with left:
        login_tab, register_tab = st.tabs(["Login", "Register"])

        with login_tab:
            with st.form("login_form"):
                register_number = st.text_input("Register number", key="login_regno")
                password = st.text_input("Password", type="password", key="login_password")
                submitted = st.form_submit_button("Login", type="primary")
            if submitted:
                student = db.login_student(register_number, password)
                if student is None:
                    st.error("Wrong register number or password.")
                else:
                    st.session_state["student"] = student
                    st.rerun()

        with register_tab:
            with st.form("register_form"):
                name = st.text_input("Student name", key="reg_name")
                register_number = st.text_input("Register number", key="reg_regno")
                password = st.text_input("Password (at least 6 characters)", type="password",
                                         key="reg_password")
                submitted = st.form_submit_button("Create account", type="primary")
            if submitted:
                ok, message = db.register_student(name, register_number, password)
                if ok:
                    st.success(message + " Open the Login tab.")
                else:
                    st.error(message)

    with right:
        st.subheader("Just want to try it?")
        st.write("Load five sample students with ten weeks of attendance each.")
        if st.button("Load sample data", key="load_sample"):
            added = db.load_sample_data(SAMPLE_CSV)
            st.success(f"Sample data ready ({added} new entries).")
        st.info(
            "Sample logins (password **student123**):\n\n"
            "- 21CS1001 - very regular\n"
            "- 21CS1002 - just safe\n"
            "- 21CS1003 - getting worse\n"
            "- 21CS1004 - getting better\n"
            "- 21CS1005 - critical"
        )


# ================================================================== dashboard

def dashboard_page(student, df):
    banner(f"Welcome, {student['name']}", f"Register number: {student['register_number']}")

    if df.empty:
        st.info("You have no attendance entries yet. Open **Add Attendance** in the menu to add your first one.")
        return

    latest = df.iloc[-1]
    total = int(latest["total_classes"])
    attended = int(latest["attended_classes"])
    absent = total - attended
    percentage = attendance_percentage(total, attended)
    status = attendance_status(percentage)

    upcoming = st.number_input("Predict my attendance after this many more classes",
                               min_value=1, max_value=500, value=20, step=5, key="upcoming")
    records = df[["total_classes", "attended_classes"]].to_dict("records")
    prediction = predict_attendance(records, int(upcoming))

    c1, c2, c3 = st.columns(3)
    c1.metric("Total classes", total)
    c2.metric("Attended classes", attended)
    c3.metric("Absent classes", absent)

    c4, c5, c6 = st.columns(3)
    c4.metric("Attendance percentage", f"{percentage:.1f}%")
    change = prediction["predicted_percentage"] - percentage
    c5.metric("AI prediction", f"{prediction['predicted_percentage']:.1f}%", f"{change:+.1f}%")
    c6.metric("Attendance status", STATUS_LABELS[status])

    # ---- warning / status message
    needed = classes_needed_for_75(total, attended)
    can_miss = classes_can_miss(total, attended)
    if status == "safe":
        text = f"✅ You are above {REQUIRED_PERCENTAGE:.0f}%. You can miss {can_miss} more class(es) and stay safe."
    elif status == "shortage":
        text = f"⚠️ Attendance shortage! Attend the next {needed} class(es) in a row to reach 75%."
    else:
        text = f"🚨 Critical shortage! You need {needed} class(es) in a row to reach 75%."
    st.markdown(f'<div class="status {status}">{text}</div>', unsafe_allow_html=True)

    if status == "safe" and prediction["predicted_status"] != "safe":
        st.warning(f"The prediction shows you falling below 75% within {int(upcoming)} classes.")

    # ---- charts
    left, right = st.columns([2, 1])
    with left:
        st.subheader("Attendance trend and prediction")
        show_figure(charts.trend_chart(df, prediction))
    with right:
        st.subheader("Attended vs absent")
        show_figure(charts.donut_chart(attended, absent))

    st.subheader("Classes attended and missed per entry")
    show_figure(charts.bar_chart(df))

    # ---- prediction details and suggestions
    left, right = st.columns(2)
    with left:
        st.subheader("How the prediction was made")
        if prediction["method"] == "linear-regression":
            st.write(
                f"A **Linear Regression** model was trained on your {len(df)} entries. "
                f"It learned that you attend about **{prediction['rate'] * 100:.0f}%** of new classes "
                f"(trend: **{prediction['trend']}**)."
            )
        else:
            st.write(
                "You have only one entry, so there is no trend to learn yet. "
                "The prediction uses your current attendance rate. Add more entries for a better prediction."
            )
        st.write(
            f"After **{int(upcoming)}** more classes you are predicted to have attended about "
            f"**{prediction['predicted_attended']:.0f} of {prediction['predicted_total']}** classes."
        )
    with right:
        st.subheader("Suggestions to improve")
        for tip in generate_suggestions(total, attended, prediction):
            st.markdown(f"- {tip}")


# ============================================================= add attendance

def add_attendance_page(student, df):
    banner("Add Attendance", "Enter the totals so far. Absent classes and the percentage are calculated for you.")

    if not df.empty:
        latest = df.iloc[-1]
        st.caption(f"Your latest entry: {int(latest['attended_classes'])} attended of "
                   f"{int(latest['total_classes'])} classes.")

    c1, c2 = st.columns(2)
    st.text_input("Student name", value=student["name"], disabled=True)
    st.text_input("Register number", value=student["register_number"], disabled=True)
    record_date = st.date_input("Date", value=date.today(), key="add_date")
    total = c1.number_input("Total classes conducted so far", min_value=1, step=1, value=1, key="add_total")
    attended = c2.number_input("Classes attended so far", min_value=0, step=1, value=0, key="add_attended")

    if attended > total:
        st.error("Attended classes cannot be more than total classes.")
    else:
        a, b = st.columns(2)
        a.metric("Classes absent", int(total - attended))
        b.metric("Attendance percentage", f"{attendance_percentage(total, attended):.1f}%")

    if st.button("Save attendance", type="primary", key="save_attendance"):
        ok, message = db.add_record(student["id"], record_date, total, attended)
        if ok:
            st.success(message + " Open the Dashboard to see the result.")
        else:
            st.error(message)


# ==================================================================== history

def history_page(student, df):
    banner("Attendance History", "Every entry you have saved.")

    if df.empty:
        st.info("No entries yet.")
        return

    table = df.rename(columns={
        "record_date": "Date",
        "total_classes": "Total classes",
        "attended_classes": "Attended",
        "absent_classes": "Absent",
        "percentage": "Percentage",
    }).drop(columns=["id"])
    st.dataframe(table, hide_index=True)

    st.download_button("Download as CSV", table.to_csv(index=False),
                       file_name="my_attendance.csv", mime="text/csv")

    st.subheader("Delete an entry")
    options = {
        f"{row.record_date} - {row.attended_classes}/{row.total_classes}": row.id
        for row in df.itertuples()
    }
    choice = st.selectbox("Choose the entry to delete", list(options.keys()), key="delete_choice")
    if st.button("Delete entry", key="delete_entry"):
        db.delete_record(options[choice], student["id"])
        st.rerun()


# ====================================================================== about

def about_page():
    banner("About this project", "AI-Based Student Attendance Predictor")
    st.markdown(
        """
        **What it does**

        - Calculates your attendance percentage from the classes conducted and attended.
        - Warns you when you fall below the required **75%**.
        - Tells you how many classes you must attend to get back to 75%.
        - Predicts your future attendance with a Machine Learning model.

        **Formulas**

        - Percentage = attended ÷ total × 100
        - Classes needed for 75% = 3 × total − 4 × attended
        - Classes you can miss = attended ÷ 0.75 − total (rounded down)

        **Technologies**

        Python, Streamlit, Pandas, Matplotlib and SQLite. The prediction uses
        least-squares linear regression.
        """
    )


# ======================================================================= main

def main():
    student = st.session_state.get("student")
    if student is None:
        login_page()
        return

    # The sidebar is the navigation menu.
    with st.sidebar:
        st.markdown("## 🎓 Attendance Predictor")
        st.write(f"**{student['name']}**  \n{student['register_number']}")
        page = st.radio("Menu", ["Dashboard", "Add Attendance", "History", "About"], key="page")
        if st.button("Logout", key="logout"):
            st.session_state.clear()
            st.rerun()

    df = db.get_records(student["id"])  # this student's entries as a DataFrame

    if page == "Dashboard":
        dashboard_page(student, df)
    elif page == "Add Attendance":
        add_attendance_page(student, df)
    elif page == "History":
        history_page(student, df)
    else:
        about_page()


main()
