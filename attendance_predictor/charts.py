"""
charts.py - draws the graphs with Matplotlib.

Each function receives data and returns a Matplotlib "figure".
app.py shows the figure on the page with st.pyplot(figure).
"""

import matplotlib

matplotlib.use("Agg")  # draw without opening a separate window
import matplotlib.pyplot as plt

BLUE = "#1d4ed8"
LIGHT_BLUE = "#93c5fd"
PALE_BLUE = "#dbeafe"
RED = "#dc2626"
GREY = "#64748b"


def _style(ax):
    """Shared clean look for every chart."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors=GREY)
    ax.grid(axis="y", color="#e2e8f0", linewidth=0.8)
    ax.set_axisbelow(True)


def trend_chart(df, prediction=None):
    """Line chart: attendance percentage as the classes go on, with the 75% line."""
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.plot(df["total_classes"], df["percentage"], color=BLUE, marker="o", linewidth=2.2,
            label="Your attendance")
    ax.fill_between(df["total_classes"], df["percentage"], color=PALE_BLUE, alpha=0.6)
    ax.axhline(75, color=RED, linestyle="--", linewidth=1.3, label="Required 75%")

    if prediction is not None:
        last_total = df["total_classes"].iloc[-1]
        last_pct = df["percentage"].iloc[-1]
        ax.plot([last_total, prediction["predicted_total"]],
                [last_pct, prediction["predicted_percentage"]],
                color=LIGHT_BLUE, linestyle="--", marker="o", linewidth=2.2, label="Prediction")

    ax.set_ylim(0, 105)
    ax.set_xlabel("Total classes conducted", color=GREY)
    ax.set_ylabel("Attendance %", color=GREY)
    ax.legend(frameon=False, loc="lower left")
    _style(ax)
    fig.tight_layout()
    return fig


def donut_chart(attended, absent):
    """Donut chart: attended against absent classes."""
    fig, ax = plt.subplots(figsize=(3.6, 3.6))
    values = [attended, absent] if attended + absent > 0 else [1, 0]
    ax.pie(values, colors=[BLUE, PALE_BLUE], startangle=90, counterclock=False,
           wedgeprops={"width": 0.38, "edgecolor": "white"})
    total = attended + absent
    pct = attended / total * 100 if total else 0
    ax.text(0, 0.06, f"{pct:.1f}%", ha="center", va="center", fontsize=20,
            fontweight="bold", color="#0f172a")
    ax.text(0, -0.2, "attended", ha="center", va="center", fontsize=10, color=GREY)
    ax.legend(["Attended", "Absent"], frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, 0.02), ncol=2)
    fig.tight_layout()
    return fig


def bar_chart(df):
    """Bar chart: attended and absent classes between one entry and the next."""
    # diff() gives the change since the previous row; the first row keeps its own value.
    attended = df["attended_classes"].diff().fillna(df["attended_classes"]).clip(lower=0)
    absent = df["absent_classes"].diff().fillna(df["absent_classes"]).clip(lower=0)
    labels = [str(d) for d in df["record_date"]]

    fig, ax = plt.subplots(figsize=(11, 3.4))
    ax.bar(labels, attended, color=BLUE, label="Attended")
    ax.bar(labels, absent, bottom=attended, color=LIGHT_BLUE, label="Absent")
    ax.set_ylabel("Classes since previous entry", color=GREY)
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right")
    _style(ax)
    fig.tight_layout()
    return fig
