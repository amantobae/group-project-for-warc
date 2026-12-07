"""Counts, from the filled-in topic_mapping.csv, the share of answers that get each checkbox option, the mean
effectiveness_rating of those answers, and the total coverage.
An answer gets an option if at least one of its fragments is in a topic mapped to that option
(a topic may map to several options: "Option A; Option B"). Coverage = share of answers with at least one option.
Shares are of the non-empty answers of the field and do not add up to 100% (multi-label).

Which column is counted: final_option if the mapping has it, otherwise option; override with --column option.
Optional fragment-level rule: a column "<column>_rule" with "regex => Option". In that topic, fragments whose
original text matches the regex (case-insensitive) get that option instead of the topic's option; the other
fragments of the topic keep the topic's option. Used for 'Student passive / reluctant' inside rating topic 42."""
import argparse
import pandas as pd
from warc_categories import clean_text
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
CLEANED_CSV = ROOT / "data" / "processed" / "warc_session_reports_2023_2026_cleaned.csv"
FRAGMENT_TOPICS_CSV = ROOT / "data" / "intermediate" / "fragment_topics.csv"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
TOPIC_MAPPING_CSV = ROOT / "results" / "topic_mapping.csv"

DATA = CLEANED_CSV
FIELD_ORDER = ["activities_took_place", "reason_for_rating", "main_reason_for_challenges", "suggested_next_steps"]


def answer_options(mapping, frags, assigned, column="option"):
    """(field, row_id, option) for every answer and every option it gets."""
    m = mapping.assign(option=mapping[column].fillna("").str.split(";")).explode("option")
    m["option"] = m.option.str.strip()
    m = m[m.option != ""][["field", "topic", "option"]]
    pairs = assigned.join(frags[["row_id", "original"]])
    out = pairs.reset_index().merge(m, on=["field", "topic"], how="left")   # one row per fragment x option

    rule_col = f"{column}_rule"
    if rule_col in mapping:
        for _, r in mapping[mapping[rule_col].fillna("").str.strip().ne("")].iterrows():
            pattern, option = (s.strip() for s in r[rule_col].split("=>"))
            hit = (out.field == r.field) & (out.topic == r.topic) & out.original.str.contains(pattern, case=False, regex=True)
            out.loc[hit, "option"] = option
    return out.dropna(subset=["option"])[["field", "row_id", "option"]].drop_duplicates()


if __name__ == "__main__":
    df = pd.read_csv(DATA)
    mapping = pd.read_csv(TOPIC_MAPPING_CSV)
    ap = argparse.ArgumentParser()
    ap.add_argument("--column", default="final_option" if "final_option" in mapping else "option")
    column = ap.parse_args().column
    frags = pd.read_csv(FRAGMENTS_CSV, index_col="frag_id")
    assigned = pd.read_csv(FRAGMENT_TOPICS_CSV, index_col="frag_id")[["field", "topic"]]
    got = answer_options(mapping, frags, assigned, column)
    got["rating"] = got.row_id.map(df.effectiveness_rating)

    pd.set_option("display.width", 160)
    print(f"Counting by column: {column}")
    summary = []
    for field in FIELD_ORDER:
        n = df[field].map(clean_text).notna().sum()
        g = got[got.field == field]
        mapped_topics = mapping[(mapping.field == field) & mapping[column].fillna("").str.strip().ne("")]
        print(f"\n=== {field}  ({n} answers, {len(mapped_topics)}/{(mapping.field == field).sum()} topics mapped)")
        if g.empty:
            print("  no options filled in yet")
        else:
            per = g.groupby("option").agg(answers=("row_id", "nunique"), mean_rating=("rating", "mean"))
            per = per.sort_values("answers", ascending=False)
            per.insert(0, "answer_share", (per.answers / n).map("{:.1%}".format))
            print(per.to_string(formatters={"mean_rating": "{:.2f}".format}))
        covered = g.drop_duplicates("row_id")
        summary.append({"field": field, "answers": n, "options": g.option.nunique(),
                        "coverage": covered.row_id.size / n,
                        "options_per_covered_answer": g.groupby("row_id").size().mean() if len(g) else 0,
                        "mean_rating_covered": covered.rating.mean(),
                        "mean_rating_not_covered": df.loc[df[field].map(clean_text).notna()
                                                          & ~df.index.isin(covered.row_id), "effectiveness_rating"].mean()})

    out = pd.DataFrame(summary).set_index("field")
    print("\n" + out.to_string(formatters={"coverage": "{:.1%}".format, "options_per_covered_answer": "{:.2f}".format,
                                          "mean_rating_covered": "{:.2f}".format, "mean_rating_not_covered": "{:.2f}".format}))
