"""Step 5 of the roadmap: evaluates the filled-in sheets from make_validation_sheets.py.

For each field (fields whose sheets are still blank are skipped):
1. Agreement between annotators A and B per option: prevalence, raw agreement and Cohen's kappa.
2. Real coverage: share of answers where an annotator ticked at least one option (A, B and the consensus).
3. Precision and recall of the automatic labels (clusters -> final_option, as in option_coverage.py)
   against the consensus labels, per option and overall (micro-average).

Consensus (team decision: disputes are not resolved by hand) = the answers where A and B agree: per option, only
those answers are used, and the answers they disagree on are left out of that option's precision/recall (their
number is shown in the `disputed` column). An option is in the consensus if both A and B ticked it
(share_consensus); consensus coverage = A and B agree on at least one ticked option.

A cell counts as ticked if it is not empty and not 0/no/false. Answers that an annotator left completely empty
(no option, no `other`) are treated as not annotated yet and left out.
The sample is stratified by rating with fixed quotas, so all shares are weighted back to the field
(weight = answers in the stratum / sampled answers in the stratum) for shares, coverage, precision and recall.
Agreement and kappa describe the annotators on the sample itself and are not weighted; `n` columns are raw counts."""
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score
from make_validation_sheets import ALLOCATION, ANNOTATORS, DATA, answers_of, sheet_path
from option_coverage import FIELD_ORDER, answer_options
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
FRAGMENT_TOPICS_CSV = ROOT / "data" / "intermediate" / "fragment_topics.csv"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
TOPIC_MAPPING_CSV = ROOT / "results" / "topic_mapping.csv"

NOT_TICKED = {"", "0", "no", "n", "false", "nan"}
META = ["row_id", "answer", "other"]


def read_sheet(path):
    s = pd.read_csv(path, dtype=str, keep_default_na=False).set_index("row_id")
    s.index = s.index.astype(int)
    opts = [c for c in s.columns if c not in META]
    ticks = s[opts].apply(lambda c: ~c.str.strip().str.lower().isin(NOT_TICKED)).astype(int)
    annotated = ticks.any(axis=1) | s.other.str.strip().ne("")
    return ticks, s.other.str.strip(), annotated


def weights(df, field, row_ids):
    pool = answers_of(df, field)
    size = pool.stratum.value_counts()
    return pool.loc[row_ids, "stratum"].map(lambda s: size[s] / ALLOCATION[s])


def wmean(x, w):
    return float((x * w).sum() / w.sum()) if w.sum() else np.nan


def kappa(a, b):
    if a.nunique() == 1 and b.nunique() == 1:
        return np.nan if a.iloc[0] == b.iloc[0] else 0.0       # both constant: kappa undefined
    return cohen_kappa_score(a, b)


def evaluate_field(field, df, auto_all):
    """Prints the per-option table; returns (summary stats, per-option table), or None if not annotated yet."""
    ticks, others, annotated = {}, {}, {}
    for a in ANNOTATORS:
        ticks[a], others[a], annotated[a] = read_sheet(sheet_path(a, field))
    A, B = ticks["A"], ticks["B"]
    if not (annotated["A"].any() and annotated["B"].any()):
        print(f"\n=== {field}: not annotated yet (A: {annotated['A'].sum()}, B: {annotated['B'].sum()} answers)")
        return None
    assert list(A.columns) == list(B.columns) and set(A.index) == set(B.index), "sheets A and B differ"
    rows = A.index[annotated["A"] & annotated["B"].reindex(A.index)]
    A, B = A.loc[rows], B.loc[rows]
    w = weights(df, field, rows)
    opts = list(A.columns)
    print(f"\n=== {field}: {len(rows)} answers annotated by both "
          f"(A left {(~annotated['A']).sum()}, B left {(~annotated['B']).sum()} empty)")

    C, agreed = A.where(A == B), A == B
    cons_covered = (A & B).any(axis=1)

    auto = auto_all[(auto_all.field == field) & auto_all.row_id.isin(rows)]
    unknown = set(auto.option) - set(opts)
    if unknown:
        print(f"  ! automatic options missing from the sheet: {sorted(unknown)}")
    P = pd.crosstab(auto.row_id, auto.option).clip(upper=1).reindex(index=rows, columns=opts, fill_value=0)

    table = []
    for o in opts:
        ok = agreed[o]
        h, p, ww = C.loc[ok, o].astype(int), P.loc[ok, o], w[ok]
        tp, fp, fn = (ww * (h & p)).sum(), (ww * (~h.astype(bool) & p.astype(bool))).sum(), (ww * (h.astype(bool) & ~p.astype(bool))).sum()
        table.append({"option": o, "share_A": wmean(A[o], w), "share_B": wmean(B[o], w),
                      "share_consensus": wmean(A[o] & B[o], w),
                      "agreement": (A[o] == B[o]).mean(), "kappa": kappa(A[o], B[o]),
                      "human_n": int(h.sum()), "auto_n": int(p.sum()), "disputed": int((~ok).sum()),
                      "precision": tp / (tp + fp) if tp + fp else np.nan,
                      "recall": tp / (tp + fn) if tp + fn else np.nan})
    t = pd.DataFrame(table).set_index("option")
    pct = "{:.1%}".format
    print(t.to_string(formatters={"share_A": pct, "share_B": pct, "share_consensus": pct, "agreement": pct, "kappa": "{:.2f}".format,
                                  "precision": "{:.2f}".format, "recall": "{:.2f}".format}))

    # micro-average over all (answer, option) cells that are part of the consensus
    h, p, ww = C.stack(), P.stack(), pd.concat({o: w for o in opts}, axis=1).stack()
    keep = agreed.stack()
    h, p, ww = h[keep].astype(bool), p[keep].astype(bool), ww[keep]
    tp, fp, fn = (ww * (h & p)).sum(), (ww * (~h & p)).sum(), (ww * (h & ~p)).sum()
    stats = {
        "answers": len(rows),
        "coverage_A": wmean(A.any(axis=1).astype(int), w), "coverage_B": wmean(B.any(axis=1).astype(int), w),
        "coverage_consensus": wmean(cons_covered.astype(int), w), "coverage_auto": wmean(P.any(axis=1).astype(int), w),
        "mean_kappa": t.kappa.mean(), "micro_precision": tp / (tp + fp) if tp + fp else np.nan,
        "micro_recall": tp / (tp + fn) if tp + fn else np.nan,
    }
    other_texts = pd.concat([others[a].loc[rows] for a in ANNOTATORS])
    other_texts = other_texts[other_texts.ne("")]
    if len(other_texts):
        print(f"  'other' filled in {len(other_texts)} times, e.g.: " + " | ".join(other_texts.head(8)))
    return stats, t


def auto_labels():
    """Automatic labels (clusters -> final_option), as in option_coverage.py."""
    return answer_options(pd.read_csv(TOPIC_MAPPING_CSV), pd.read_csv(FRAGMENTS_CSV, index_col="frag_id"),
                          pd.read_csv(FRAGMENT_TOPICS_CSV, index_col="frag_id")[["field", "topic"]], "final_option")


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    df = pd.read_csv(DATA)
    auto_all = auto_labels()
    summary = {f: r[0] for f in FIELD_ORDER if (r := evaluate_field(f, df, auto_all)) is not None}
    if summary:
        out = pd.DataFrame(summary).T
        pct = "{:.1%}".format
        print("\n" + out.to_string(formatters={"answers": "{:.0f}".format,
                                               **{c: pct for c in out.columns if c.startswith("coverage")},
                                               "mean_kappa": "{:.2f}".format, "micro_precision": "{:.2f}".format,
                                               "micro_recall": "{:.2f}".format}))
