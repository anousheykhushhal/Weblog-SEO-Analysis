"""
eda_helpers.py  (owner: Ali Murad)
Small reusable functions for notebooks/03_eda_seo_analysis.ipynb.
Keeping them here makes the notebook shorter and easier to read.

All paths are relative to the notebooks/ folder, because the notebook is run from there.
"""
import os
import matplotlib.pyplot as plt

FIG_DIR = "../outputs/figures"   # where PNG / HTML charts are saved
TABLE_DIR = "../outputs/tables"  # where result CSVs are saved (Jalal's dashboard reads these)


def save_fig(fig, name, dpi=150):
    """Save a Matplotlib figure as PNG (dpi 150, as the spec requires).
    Use names like 'eda_04_top404.png'."""
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, name)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    print("saved figure ->", path)


def save_html(fig, name):
    """Save a Plotly figure as an interactive HTML file (no extra packages needed)."""
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, name)
    fig.write_html(path)
    print("saved figure ->", path)


def save_table(df, name, index=False):
    """Save a DataFrame as CSV in outputs/tables.
    IMPORTANT: file names and column names must match the spec exactly,
    because Jalal's dashboard loads these files by name."""
    os.makedirs(TABLE_DIR, exist_ok=True)
    path = os.path.join(TABLE_DIR, name)
    df.to_csv(path, index=index)
    print("saved table  ->", path, f"({len(df)} rows)")


def top_n(df, col, n=10):
    """Most common values of a column, with counts and percentages side by side
    (the spec asks us to always show counts next to percentages)."""
    counts = df[col].value_counts().head(n)
    out = counts.to_frame("count")
    out["share_pct"] = (counts / len(df) * 100).round(2)
    return out


def shorten(text, n=40):
    """Cut long URLs to n characters so chart labels stay readable (spec: 40 chars)."""
    text = str(text) if str(text) != "" else "(empty)"
    return text if len(text) <= n else text[: n - 3] + "..."


def hbar(series, title, xlabel, name=None, n=15, log=False, color="#4C72B0"):
    """Horizontal bar chart of the top-n items of a Series (index = label, value = number).
    Horizontal bars are best for long URL names. Optionally saves the figure."""
    s = series.head(n)[::-1]  # reverse so the biggest bar is on top
    fig, ax = plt.subplots(figsize=(9, max(3, 0.38 * len(s) + 1)))
    ax.barh([shorten(i) for i in s.index], s.values, color=color)
    if log:
        ax.set_xscale("log")
        xlabel += " (log scale)"
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    for y, v in enumerate(s.values):  # print the number at the end of each bar
        ax.text(v, y, f" {v:,.0f}" if v >= 10 else f" {v:.2f}", va="center", fontsize=8)
    if name:
        save_fig(fig, name)
    plt.show()