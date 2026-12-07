"""Step 7 of the roadmap: final figures for the new checkbox options (style of warc_visualizations.py).
Figures 01-05 are made by warc_visualizations.py and are not touched here; these are numbered from 10.

10  coverage of the checkbox list per field: annotator A, annotator B, consensus (A and B agree), automatic labels
11a-d  share of answers per option, one file per field, from the annotated sample (weighted back to the field), not the
       automatic labels
12  Cohen's kappa A-B per option; options at or below KAPPA_MIN are marked
13  mean effectiveness_rating per option for reason_for_rating and challenges (automatic labels, approximate)

Consensus = answers where A and B agree (team decision, disputes are not resolved by hand).
Annotators A and B are two instances of an LLM, not people."""
import contextlib
import io
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from evaluate_validation import auto_labels, evaluate_field
from make_validation_sheets import DATA
from option_coverage import FIELD_ORDER
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
FIGURES_FINAL = ROOT / "figures" / "final"

OUT = FIGURES_FINAL
KAPPA_MIN = 0.75
NAVY, BLUE, LIGHT, GREY, RED = "#1F3864", "#2E6DA4", "#9DB9D9", "#6B7280", "#C0504D"
FIELD_NAME = {"activities_took_place": "Activities", "reason_for_rating": "Reason for rating",
              "main_reason_for_challenges": "Main reason for challenges", "suggested_next_steps": "Suggested next steps"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left", "figure.dpi": 100,
})
SAMPLE_NOTE = ("Annotated sample: 100 answers per field, stratified by rating and weighted back to the field. "
               "Annotators A and B are two instances of an LLM; consensus = A and B agree.")


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


def title(fig, t, sub, y=0.985):
    fig.text(0.01, y, t, fontsize=15, fontweight="bold", color=NAVY, ha="left", va="top")
    fig.text(0.01, y - 0.045, sub, fontsize=9.5, color=GREY, ha="left", va="top")


def pct_axis(ax, axis="x"):
    (ax.xaxis if axis == "x" else ax.yaxis).set_major_formatter(lambda v, _: f"{v:.0f}%")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    df = pd.read_csv(DATA)
    auto = auto_labels()
    with contextlib.redirect_stdout(io.StringIO()):          # evaluate_field prints its tables; not needed here
        res = {f: evaluate_field(f, df, auto) for f in FIELD_ORDER}
    stats = pd.DataFrame({f: r[0] for f, r in res.items()}).T
    tables = {f: r[1] for f, r in res.items()}

    # ═════════════ FIG 10: coverage per field ═════════════
    cols = [("coverage_A", "Annotator A", BLUE), ("coverage_B", "Annotator B", LIGHT),
            ("coverage_consensus", "Consensus (A and B agree)", NAVY), ("coverage_auto", "Automatic labels", GREY)]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    x, wd = range(len(FIELD_ORDER)), 0.2
    for k, (c, lab, color) in enumerate(cols):
        vals = stats[c].astype(float).values * 100
        bars = ax.bar([i + (k - 1.5) * wd for i in x], vals, wd * 0.92, color=color, label=lab)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.0f}%", ha="center", fontsize=8)
    ax.set_xticks(list(x), [FIELD_NAME[f].replace(" for ", "\nfor ").replace("ed next", "ed\nnext") for f in FIELD_ORDER])
    ax.set_ylim(0, 105)
    ax.set_ylabel("% of answers with at least one option")
    pct_axis(ax, "y")
    ax.tick_params(axis="x", length=0)
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.13), fontsize=8.5)
    title(fig, "How many answers the checkbox list covers",
          "Coverage = share of answers where at least one option applies. The rest would go to \"Other\".", y=1.04)
    fig.text(0.01, -0.1, SAMPLE_NOTE + "\nConsensus coverage is a lower bound: answers where A and B share no option "
             "count as not covered.", fontsize=8, color=GREY)
    save(fig, "10_coverage_by_field.png")

    # ═════════════ FIG 11a-d: option shares from the annotated sample, one file per field ═════════════
    for letter, f in zip("abcd", FIELD_ORDER):
        t = tables[f].sort_values("share_consensus")
        y = list(range(len(t)))
        height = 0.5 * len(t) + 2.6
        fig, ax = plt.subplots(figsize=(10, height))
        inch = 1 / height                                   # one inch in figure coordinates
        fig.subplots_adjust(left=0.36, right=0.97, top=1 - 1.0 * inch, bottom=1.3 * inch)
        ax.barh(y, t.share_consensus * 100, color=BLUE, height=0.68, label="Consensus (A and B agree)")
        ax.scatter(t.share_A * 100, y, marker="|", s=150, color=NAVY, zorder=3, label="Annotator A")
        ax.scatter(t.share_B * 100, y, marker="|", s=150, color=RED, zorder=3, label="Annotator B")
        hi = t[["share_A", "share_B", "share_consensus"]].max(axis=1) * 100
        for i, (v, h) in enumerate(zip(t.share_consensus * 100, hi)):
            ax.text(h + 1, i, f"{v:.0f}%", va="center", fontsize=9, color="#333")
        ax.set_yticks(y, t.index)
        ax.set_xlim(0, max(hi) * 1.18)
        pct_axis(ax)
        ax.set_xlabel("% of answers")
        ax.tick_params(axis="y", length=0)
        fig.legend(*ax.get_legend_handles_labels(), frameon=False, ncol=3, fontsize=8.5,
                   loc="lower left", bbox_to_anchor=(0.0, 0.45 * inch))
        title(fig, f"{FIELD_NAME[f]}: how often each checkbox option applies",
              "Bars: both annotators ticked the option; ticks: each annotator separately. "
              "Several options per answer are allowed.", y=1 - 0.1 * inch)
        fig.texts[-1].set_y(1 - 0.48 * inch)
        fig.text(0.01, 0.05 * inch, SAMPLE_NOTE.replace("; consensus", ";\nconsensus")
                 + " Shares come from the annotated sample, not from the automatic labels.", fontsize=8, color=GREY)
        save(fig, f"11{letter}_option_shares_{f}.png")

    # ═════════════ FIG 12: kappa per option ═════════════
    k = pd.concat({FIELD_NAME[f]: tables[f].kappa for f in FIELD_ORDER}).rename("kappa").reset_index()
    k.columns = ["field", "option", "kappa"]
    k = k.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9.5, 8.5))
    low = k.kappa.round(2) <= KAPPA_MIN
    colors = [RED if v else BLUE for v in low]
    ax.barh(k.index, k.kappa, color=colors, height=0.7)
    for i, (v, lo) in enumerate(zip(k.kappa, low)):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center", fontsize=8.5, color=RED if lo else "#333")
    ax.set_yticks(k.index, k.option, fontsize=8.5)
    ax.axvline(KAPPA_MIN, color=NAVY, ls="--", lw=1)
    ax.text(KAPPA_MIN - 0.01, len(k) - 0.3, f"{KAPPA_MIN}", color=NAVY, fontsize=8.5, ha="right")
    for name, g in k.groupby("field", sort=False):          # field labels and separators
        ax.text(1.13, g.index.max() - (len(g) - 1) / 2, name, va="center", ha="left", fontsize=9,
                fontweight="bold", color=NAVY)
        if g.index.min() > 0:
            ax.axhline(g.index.min() - 0.5, color=LIGHT, lw=0.8)
    ax.set_xlim(0, 1.12)
    ax.set_ylim(-0.6, len(k) - 0.4)
    ax.set_xlabel("Cohen's kappa between annotators A and B (1 = perfect agreement)")
    ax.tick_params(axis="y", length=0)
    title(fig, "How consistently the options can be applied",
          f"Red = kappa {KAPPA_MIN} or below: the definition is ambiguous and needs a clearer hint on the form.", y=0.99)
    fig.text(0.01, 0.0, "A and B are two instances of an LLM, so kappa is likely higher than it would be for two people.",
             fontsize=8, color=GREY)
    save(fig, "12_kappa_by_option.png")

    # ═════════════ FIG 13: mean rating per option (approximate) ═════════════
    auto["rating"] = auto.row_id.map(df.effectiveness_rating)
    r = df.effectiveness_rating
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6))
    for ax, f in zip(axes, ["reason_for_rating", "main_reason_for_challenges"]):
        rr = auto[auto.field == f].groupby("option").rating.agg(["mean", "size"]).sort_values("mean")
        cols = [RED if v < r.mean() - 0.15 else BLUE for v in rr["mean"]]
        ax.barh(rr.index, rr["mean"], color=cols, height=0.68)
        for i, (_, row) in enumerate(rr.iterrows()):
            ax.text(row["mean"] + 0.01, i, f"{row['mean']:.2f}  (n={int(row['size'])})", va="center", fontsize=8.5)
        ax.axvline(r.mean(), color=NAVY, ls="--", lw=1)
        ax.text(r.mean() + 0.01, -0.9, f"overall {r.mean():.2f}", color=NAVY, fontsize=8.5, ha="left")
        ax.set_xlim(3.5, 5.0)
        ax.set_ylim(-1.2, len(rr) - 0.4)
        ax.set_xlabel("Mean rating when the option applies (axis starts at 3.5)")
        ax.tick_params(axis="y", length=0)
        ax.set_title(FIELD_NAME[f])
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    title(fig, "Which options go with lower ratings (approximate)",
          f"Red = more than 0.15 below the overall mean ({r.mean():.2f}). Ratings are heavily skewed to 5.")
    fig.text(0.01, -0.02, "Approximate: options come from the automatic labels (clusters -> final options, precision "
             "and recall about 0.55-0.70), all answers of each field.", fontsize=8, color=GREY)
    save(fig, "13_rating_by_option.png")
