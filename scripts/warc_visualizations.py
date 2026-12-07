#!/usr/bin/env python3
"""
WARC project - data visualisation.
Usage:  python scripts/warc_visualizations.py [cleaned_data.csv] [output_dir]
Needs:  pandas numpy matplotlib   (warc_categories.py must lie next to this file)
Outputs: PNG figures + WARC_visualizations.pdf (figures/exploratory/) + results/WARC_with_categories.csv
         (with an explicit output_dir, the CSV goes there too)
"""
import re, sys, os, warnings, shutil
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from warc_categories import CHALLENGE, ACTIVITY, NEXTSTEP, clean_text, categorise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
CATEGORIES_CSV = ROOT / "results" / "WARC_with_categories.csv"
CLEANED_CSV = ROOT / "data" / "processed" / "warc_session_reports_2023_2026_cleaned.csv"
FIGURES_EXPLORATORY = ROOT / "figures" / "exploratory"

warnings.filterwarnings("ignore")

SRC = sys.argv[1] if len(sys.argv) > 1 else CLEANED_CSV
OUT = sys.argv[2] if len(sys.argv) > 2 else FIGURES_EXPLORATORY
CSV_OUT = os.path.join(OUT, "WARC_with_categories.csv") if len(sys.argv) > 2 else CATEGORIES_CSV
os.makedirs(OUT, exist_ok=True)

# Remove old combined rating file if it exists
old_rating_file = os.path.join(OUT, "04_rating.png")
if os.path.exists(old_rating_file):
    os.remove(old_rating_file)

NAVY, BLUE, LIGHT, GREY, RED = "#1F3864", "#2E6DA4", "#9DB9D9", "#6B7280", "#C0504D"
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "axes.titlelocation": "left",
    "figure.dpi": 100
})

# ───────────── load + light cleaning ─────────────
d = pd.read_csv(SRC)
if "semester" in d.columns and "academic_year" in d.columns:
    d["term"] = d["semester"] + " " + d["academic_year"].astype(str)
if "report_type" in d.columns:
    d["report"] = d["report_type"].str.replace("Writing ", "", regex=False)

n_raw = len(d)
TEXT = ["activities_took_place", "reason_for_rating", "main_reason_for_challenges", "suggested_next_steps"]
is_test = d[TEXT].apply(lambda c: c.astype(str).str.strip().str.lower().isin(["test", "tests", "testing"])).any(axis=1)
d = d[~is_test].reset_index(drop=True)
for c in TEXT:
    d[c] = d[c].map(clean_text)
print(f"rows: {n_raw} -> {len(d)} (dropped {n_raw - len(d)} test rows)")

# categories
CH = categorise(d["main_reason_for_challenges"], CHALLENGE)
AC = categorise(d["activities_took_place"], ACTIVITY)
NS = categorise(d["suggested_next_steps"], NEXTSTEP)
has_ch = d["main_reason_for_challenges"].notna()
has_ac = d["activities_took_place"].notna()
has_ns = d["suggested_next_steps"].notna()

# ───────────── helpers ─────────────
pdf_path = os.path.join(OUT, "WARC_visualizations.pdf")
pdf = PdfPages(pdf_path)

def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=170, bbox_inches="tight", facecolor="white")
    pdf.savefig(fig, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)

def hbar(ax, s, color=BLUE, fmt="{:.0f}%", xmax=None):
    s = s.sort_values()
    bars = ax.barh(s.index, s.values * 100, color=color, height=0.68)
    for b, v in zip(bars, s.values):
        ax.text(b.get_width() + 0.6, b.get_y() + b.get_height() / 2, fmt.format(v * 100), va="center", fontsize=9, color="#333")
    ax.set_xlim(0, xmax or max(s.values) * 100 * 1.15)
    ax.set_xlabel("% of answers")
    ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    ax.tick_params(axis="y", length=0)

def title(fig, t, sub, y=0.985):
    fig.text(0.01, y, t, fontsize=15, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.01, y - 0.045, sub, fontsize=9.5, color=GREY, ha="left", va="top")

NOTE = "One answer can belong to several categories, so shares add up to more than 100%. Categories come from keyword rules (see warc_categories.py)."

# ═════════════ FIG 1: challenges ═════════════
s = CH[has_ch].drop(columns="Other / unclear").mean()
fig, ax = plt.subplots(figsize=(9, 6.2))
hbar(ax, s)
n_oth = CH.loc[has_ch, "Other / unclear"].mean()
title(fig, "Main reasons for students' challenges",
      f"Tutors' answers to \"main reason for the student's challenges\" (n = {has_ch.sum():,}). {n_oth:.0%} of answers fit no category.",
      y=1.02)
fig.text(0.01, -0.02, NOTE, fontsize=8, color=GREY)
save(fig, "01_challenges_overall.png")

# ═════════════ FIG 2: activities ═════════════
s_ac = AC[has_ac].drop(columns="Other / unclear").mean()
fig, ax = plt.subplots(figsize=(9, 5.6))
hbar(ax, s_ac, xmax=70)
title(fig, "What tutors and tutees did in the session",
      f"Tutors' answers to \"what activities took place\" (n = {has_ac.sum():,}); {AC.loc[has_ac, 'Other / unclear'].mean():.0%} fit no category.",
      y=1.02)
fig.text(0.01, -0.02, NOTE, fontsize=8, color=GREY)
save(fig, "02_activities_overall.png")

# ═════════════ FIG 3: next steps ═════════════
s_ns = NS[has_ns].drop(columns="Other / unclear").mean()
fig, ax = plt.subplots(figsize=(9, 6))
hbar(ax, s_ns)
title(fig, "What tutors recommend as next steps",
      f"Tutors' answers to \"what should be done to address these challenges\" (n = {has_ns.sum():,}); {NS.loc[has_ns, 'Other / unclear'].mean():.0%} fit no category.",
      y=1.02)
fig.text(0.01, -0.02, NOTE, fontsize=8, color=GREY)
save(fig, "03_nextsteps_overall.png")

# ═════════════ FIG 4: rating distribution ═════════════
r = d["effectiveness_rating"]
fig, ax = plt.subplots(figsize=(7, 5))
cnt = r.value_counts(normalize=True).reindex([1, 2, 3, 4, 5]).fillna(0)
bars = ax.bar(cnt.index.astype(int), cnt.values * 100, color=[LIGHT] * 4 + [BLUE], width=0.65)
for b, v in zip(bars, cnt.values):
    ax.text(b.get_x() + b.get_width() / 2, v * 100 + 1, f"{v:.0%}", ha="center", fontsize=9.5)
ax.set_xlabel("Rating (1 = not effective, 5 = extremely effective)")
ax.set_ylabel("% of sessions")
ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
ax.set_ylim(0, 85)
title(fig, "Rating distribution",
      f"Mean rating {r.mean():.2f}; {int((r == 5).sum()) / len(r):.0%} rated 5. Ratings are heavily skewed to 5.",
      y=1.04)
save(fig, "04_rating_distribution.png")

# ═════════════ FIG 5: which challenges go with lower ratings ═════════════
fig, ax = plt.subplots(figsize=(9, 6.2))
rows = {}
for k in [c for c in CH.columns if c != "Other / unclear"]:
    m = has_ch & (CH[k] == 1)
    if m.sum() >= 40:
        rows[k] = (r[m].mean(), m.sum())
rr = pd.DataFrame(rows, index=["mean", "n"]).T.sort_values("mean")
cols = [RED if v < r.mean() - 0.15 else BLUE for v in rr["mean"]]
ax.barh(rr.index, rr["mean"], color=cols, height=0.68)
for i, (k, row) in enumerate(rr.iterrows()):
    ax.text(row["mean"] + 0.01, i, f"{row['mean']:.2f}  (n={int(row['n'])})", va="center", fontsize=8.5)
ax.axvline(r.mean(), color=NAVY, ls="--", lw=1)
ax.text(r.mean() + 0.01, -0.9, f"overall {r.mean():.2f}", color=NAVY, fontsize=8.5, ha="left")
ax.set_xlim(3.8, 5.0)
ax.set_ylim(-1.2, len(rr) - 0.4)
ax.set_xlabel("Mean rating when the reason is mentioned (axis starts at 3.8)")
ax.tick_params(axis="y", length=0)
title(fig, "Which challenges go with lower ratings",
      f"Ratings are heavily skewed to 5. Red = more than 0.15 below overall mean ({r.mean():.2f}).",
      y=1.02)
save(fig, "05_rating_by_challenge.png")

# Close and finalize PDF
pdf.close()
print("saved PDF:", pdf_path)
if os.path.exists(ROOT / "WARC_visualizations.pdf"):
    shutil.copyfile(pdf_path, ROOT / "WARC_visualizations.pdf")
    print("updated root WARC_visualizations.pdf")

# ═════════════ export coded data ═════════════
out = d.copy()
out = pd.concat([out, CH.add_prefix("challenge__"), AC.add_prefix("activity__"), NS.add_prefix("nextstep__")], axis=1)
out.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")
print("done:", out.shape)
