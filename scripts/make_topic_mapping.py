"""Builds topic_mapping.csv: one row per fine topic of each field (from clustering.py), to be filled in by hand.
The `option` column says which checkbox option a topic belongs to. It is pre-filled with the regex category only where
that category covers >= REGEX_MIN of the topic's fragments; every other topic is left empty for manual labelling.
Several options for one topic can be written as "Option A; Option B". Empty option = topic is not used.
The automatic groups from clustering.py (groups.csv) are deliberately not used here.

The file is meant to be edited by hand, so it is not overwritten unless --force is given."""
import os
import sys
import numpy as np
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
EMBEDDINGS_NPY = ROOT / "data" / "intermediate" / "embeddings.npy"
FRAGMENT_TOPICS_CSV = ROOT / "data" / "intermediate" / "fragment_topics.csv"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
TOPIC_MAPPING_CSV = ROOT / "results" / "topic_mapping.csv"
TOPICS_CSV = ROOT / "results" / "topics.csv"

OUT = TOPIC_MAPPING_CSV
REGEX_MIN = 0.7
N_EXAMPLES = 5
FIELD_ORDER = ["activities_took_place", "reason_for_rating", "main_reason_for_challenges", "suggested_next_steps"]


def central_examples(frag_ids, frags, emb, n=N_EXAMPLES):
    """The n distinct original fragments closest to the topic centroid (cosine; embeddings are L2-normalised)."""
    vecs = emb[frags.index.get_indexer(frag_ids)]
    centroid = vecs.mean(axis=0)
    order = np.argsort(-(vecs @ centroid))
    seen, out = set(), []
    for i in order:
        text = frags.at[frag_ids[i], "original"]
        if text.lower() not in seen:
            seen.add(text.lower())
            out.append(text)
        if len(out) == n:
            break
    return " | ".join(out)


if __name__ == "__main__":
    if os.path.exists(OUT) and "--force" not in sys.argv:
        sys.exit(f"{OUT} already exists (it may hold manual labels). Use --force to rebuild it.")

    frags = pd.read_csv(FRAGMENTS_CSV, index_col="frag_id")
    emb = np.load(EMBEDDINGS_NPY)
    assigned = pd.read_csv(FRAGMENT_TOPICS_CSV, index_col="frag_id")
    topics = pd.read_csv(TOPICS_CSV)

    ids = assigned[assigned.topic >= 0].groupby(["field", "topic"]).apply(lambda d: list(d.index), include_groups=False)
    m = topics[["field", "topic", "answers", "answer_share", "keywords", "regex_top", "regex_top_share"]].copy()
    m["examples"] = [central_examples(ids[(f, t)], frags, emb) for f, t in zip(m.field, m.topic)]
    m["option"] = m.regex_top.where(m.regex_top_share >= REGEX_MIN, "")

    m["field"] = pd.Categorical(m.field, FIELD_ORDER, ordered=True)
    m = m.sort_values(["field", "answer_share"], ascending=[True, False])
    m = m[["field", "topic", "answers", "answer_share", "keywords", "examples", "regex_top", "regex_top_share", "option"]]
    m.to_csv(OUT, index=False)

    filled = m.option.ne("")
    print(f"{OUT}: {len(m)} topics, option pre-filled for {filled.sum()}")
    print(m.assign(filled=filled).groupby("field", observed=True).agg(topics=("topic", "size"), prefilled=("filled", "sum")).to_string())
