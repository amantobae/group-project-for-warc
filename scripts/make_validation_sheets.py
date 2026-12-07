"""Step 5 of the roadmap: blank annotation sheets for manual validation of the final checkbox options.

For each of the 4 open-ended fields, N answers are drawn at random (SEED), stratified by effectiveness_rating.
Ratings are skewed (~73% fives, ~6% at 1-3), so proportional sampling would give ~6 low-rated answers out of 100;
instead each stratum gets a fixed quota (ALLOCATION). evaluate_validation.py weights the answers back
(weight = stratum size / stratum quota) when it estimates coverage for the whole field.

Output: validation/A/<field>.csv and validation/B/<field>.csv, identical blank copies for annotators A and B:
row_id, answer (full text), one empty column per final option, other (free text if nothing fits).
Rows are shuffled; the rating and the automatic labels are not in the sheets, so they cannot bias the annotators.
Annotators put 1 in every option that applies (several are allowed) and leave the rest empty.
Existing sheets are not overwritten unless --force is given (they may already hold annotations)."""
import os
import sys
import pandas as pd
from option_coverage import FIELD_ORDER, answer_options
from warc_categories import clean_text
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
CLEANED_CSV = ROOT / "data" / "processed" / "warc_session_reports_2023_2026_cleaned.csv"
FRAGMENT_TOPICS_CSV = ROOT / "data" / "intermediate" / "fragment_topics.csv"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
TOPIC_MAPPING_CSV = ROOT / "results" / "topic_mapping.csv"
VALIDATION_DIR = ROOT / "validation"

DATA = CLEANED_CSV
OUT_DIR = VALIDATION_DIR
ANNOTATORS = ["A", "B"]
SEED = 42
ALLOCATION = {"1-3": 20, "4": 25, "5": 55}          # answers per rating stratum, 100 per field


def stratum(rating):
    return "1-3" if rating <= 3 else str(int(rating))


def answers_of(df, field):
    """Non-empty answers of a field with their rating stratum (same definition as everywhere else: clean_text)."""
    text = df[field].map(clean_text)
    out = pd.DataFrame({"answer": text, "stratum": df.effectiveness_rating.map(stratum)})
    return out[text.notna()]


def sample_field(df, field):
    pool = answers_of(df, field)
    parts = [pool[pool.stratum == s].sample(n=k, random_state=SEED) for s, k in ALLOCATION.items()]
    return pd.concat(parts).sample(frac=1, random_state=SEED)          # shuffle so strata are mixed


def final_options(mapping, frags, assigned):
    """Final options per field, most frequent first (incl. options that come only from a fragment rule)."""
    got = answer_options(mapping, frags, assigned, "final_option")
    counts = got.groupby(["field", "option"]).row_id.nunique().reset_index()
    return {f: counts[counts.field == f].sort_values("row_id", ascending=False).option.tolist() for f in FIELD_ORDER}


def sheet_path(annotator, field):
    return os.path.join(OUT_DIR, annotator, f"{field}.csv")


if __name__ == "__main__":
    existing = [p for a in ANNOTATORS for f in FIELD_ORDER if os.path.exists(p := sheet_path(a, f))]
    if existing and "--force" not in sys.argv:
        sys.exit(f"{len(existing)} sheet(s) already exist, e.g. {existing[0]}. Use --force to overwrite them.")

    df = pd.read_csv(DATA)
    options = final_options(pd.read_csv(TOPIC_MAPPING_CSV), pd.read_csv(FRAGMENTS_CSV, index_col="frag_id"),
                            pd.read_csv(FRAGMENT_TOPICS_CSV, index_col="frag_id")[["field", "topic"]])

    for field in FIELD_ORDER:
        s = sample_field(df, field)
        sheet = pd.DataFrame({"row_id": s.index, "answer": s.answer.values})
        for opt in options[field]:
            sheet[opt] = ""
        sheet["other"] = ""
        for a in ANNOTATORS:
            os.makedirs(os.path.join(OUT_DIR, a), exist_ok=True)
            sheet.to_csv(sheet_path(a, field), index=False)
        print(f"{field}: {len(sheet)} answers {s.stratum.value_counts().reindex(list(ALLOCATION)).to_dict()}, "
              f"{len(options[field])} options -> {', '.join(sheet_path(a, field) for a in ANNOTATORS)}")
