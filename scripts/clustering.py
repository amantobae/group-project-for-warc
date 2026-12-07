"""Step 3 of the roadmap: cluster the fragments of each open-ended field separately with BERTopic (UMAP -> HDBSCAN),
using the embeddings from embeddings.py (fragments without template openings and filler, see embeddings.py).

1. Fine topics. Tutors often paste the same sentence into many reports ("Practice makes perfect"), so the model is
   fitted on unique fragments (lower-cased, punctuation removed) and the topics are mapped back to every copy.
2. Groups. The fine topics are merged into N_GROUPS groups: a hierarchy of the topic embeddings (mean embedding of
   the topic's fragments, i.e. by meaning, not by shared keywords) with Ward linkage, cut into N_GROUPS clusters and
   merged with BERTopic merge_topics. BERTopic reduce_topics uses average linkage, which chained the topics into one
   group with 60-78% of answers plus single-topic groups; Ward gives groups of comparable size.
   The groups are the candidates for checkboxes.

Coverage is counted per answer: an answer is covered if at least one of its fragments is not HDBSCAN noise.
Output: fragment_topics.csv (frag_id, field, topic, group; -1 = noise), topics.csv (fine topics), groups.csv (groups)."""
import re
import numpy as np
import pandas as pd
from bertopic import BERTopic
from hdbscan import HDBSCAN
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.preprocessing import normalize
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer
from umap import UMAP
from warc_categories import ACTIVITY, CHALLENGE, NEXTSTEP, categorise, clean_text
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
CLEANED_CSV = ROOT / "data" / "processed" / "warc_session_reports_2023_2026_cleaned.csv"
EMBEDDINGS_NPY = ROOT / "data" / "intermediate" / "embeddings.npy"
FRAGMENT_TOPICS_CSV = ROOT / "data" / "intermediate" / "fragment_topics.csv"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
GROUPS_CSV = ROOT / "results" / "groups.csv"
TOPICS_CSV = ROOT / "results" / "topics.csv"

DATA = CLEANED_CSV
RULES = {
    "reason_for_rating": None,                 # no regex categories yet
    "suggested_next_steps": NEXTSTEP,
    "main_reason_for_challenges": CHALLENGE,
    "activities_took_place": ACTIVITY,
}
N_GROUPS = {"reason_for_rating": 12, "suggested_next_steps": 12, "main_reason_for_challenges": 12,
            "activities_took_place": 12}
SEED = 42

# words that appear in every kind of answer and only blur the topic keywords
DOMAIN_STOP = ["tutee", "tutees", "student", "students", "session", "sessions", "essay", "essays", "needs", "need",
               "did", "work", "able", "help", "helped", "good", "really", "also", "lot", "bit", "quite", "make"]


def min_cluster_size(n_unique):
    """~0.4% of the field's unique fragments, at least 15. With 'leaf' selection this gives fine, homogeneous clusters
    (the largest covers <10% of answers); 'eom' produced one catch-all cluster with up to 40% of answers."""
    return max(15, round(0.004 * n_unique))


def normalise(fragment):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", fragment.lower()).split())


def fit_topics(docs, emb, mcs):
    model = BERTopic(
        umap_model=UMAP(n_neighbors=15, n_components=5, min_dist=0.0, metric="cosine", random_state=SEED),
        hdbscan_model=HDBSCAN(min_cluster_size=mcs, min_samples=10, metric="euclidean",
                              cluster_selection_method="leaf", prediction_data=True),
        vectorizer_model=CountVectorizer(stop_words=sorted(ENGLISH_STOP_WORDS.union(DOMAIN_STOP)),
                                         ngram_range=(1, 2), min_df=3),
        top_n_words=8,
    )
    topics, _ = model.fit_transform(docs, embeddings=emb)
    return model, np.asarray(topics)


def greedy_coverage(pairs, n_answers):
    """pairs: (row_id, label) without noise. Returns cumulative answer coverage after each greedily added label."""
    sets = pairs.groupby("label")["row_id"].apply(set).to_dict()
    covered, curve = set(), []
    while sets:
        best = max(sets, key=lambda t: len(sets[t] - covered))
        covered |= sets.pop(best)
        curve.append(len(covered) / n_answers)
    return curve


def merge_groups(model, docs, n_groups):
    """Ward hierarchy on the fine topics' embeddings, cut into n_groups; merges the topics in place."""
    emb = normalize(model.topic_embeddings_[model._outliers:])        # rows = topics 0..n-1 (noise row skipped)
    cut = fcluster(linkage(emb, method="ward"), t=n_groups, criterion="maxclust")
    merges = [list(np.flatnonzero(cut == c)) for c in np.unique(cut)]
    model.merge_topics(docs, [m for m in merges if len(m) > 1])


def label_table(part, col, model, answers, rules):
    """One row per label in part[col]: size, share of answers, keywords and examples from the model, regex comparison."""
    lab = part[part[col] >= 0]
    tbl = lab.groupby(col).agg(fragments=("fragment", "size"), answers=("row_id", "nunique")).reset_index()
    tbl["answer_share"] = (tbl.answers / len(answers)).round(4)
    tbl["keywords"] = tbl[col].map(lambda t: ", ".join(w for w, _ in model.get_topic(t)))
    tbl["examples"] = tbl[col].map(lambda t: " | ".join(model.get_representative_docs(t)[:4]))
    if rules is not None:
        # dominant regex category of the fragments with this label; share of fragments regex does not catch;
        # number of fragments from answers that regex calls 'Other / unclear'
        cat = categorise(lab.original, rules).drop(columns="Other / unclear")
        by = cat.groupby(lab[col].values).mean()
        tbl["regex_top"] = tbl[col].map(by.idxmax(axis=1))
        tbl["regex_top_share"] = tbl[col].map(by.max(axis=1)).round(3)
        tbl["regex_none_share"] = tbl[col].map(cat.sum(axis=1).eq(0).groupby(lab[col].values).mean()).round(3)
        other_rows = answers.index[categorise(answers, rules)["Other / unclear"] == 1]
        tbl["from_regex_other"] = tbl[col].map(lab[lab.row_id.isin(other_rows)].groupby(col).size()).fillna(0).astype(int)
    return tbl.sort_values("answers", ascending=False)


def coverage_stats(part, col, n_answers):
    lab = part[part[col] >= 0]
    curve = greedy_coverage(lab[["row_id", col]].rename(columns={col: "label"}).drop_duplicates(), n_answers)
    return {"labels": lab[col].nunique(), "answer_coverage": round(lab.row_id.nunique() / n_answers, 3),
            "labels_for_80%": next((i + 1 for i, c in enumerate(curve) if c >= 0.8), None)}


def describe_field(field, frags, emb, df):
    part = frags[frags.field == field].copy()
    part["key"] = part.fragment.map(normalise)
    uniq = part[~part.key.duplicated()]
    docs = uniq.fragment.tolist()
    answers = df[field].map(clean_text).dropna()
    rules = RULES[field]

    model, topics = fit_topics(docs, emb[frags.index.get_indexer(uniq.index)], min_cluster_size(len(uniq)))
    part["topic"] = part.key.map(dict(zip(uniq.key, topics)))
    fine = label_table(part, "topic", model, answers, rules)

    merge_groups(model, docs, N_GROUPS[field])
    part["group"] = part.key.map(dict(zip(uniq.key, model.topics_)))
    fine["group"] = fine.topic.map(part.groupby("topic").group.first())
    groups = label_table(part, "group", model, answers, rules)
    groups["fine_topics"] = groups.group.map(fine.groupby("group").topic.apply(lambda s: " ".join(map(str, sorted(s)))))

    stats = {"fragments": len(part), "unique": len(uniq), "noise_frags": round((part.topic == -1).mean(), 3),
             **{f"fine_{k}": v for k, v in coverage_stats(part, "topic", len(answers)).items()},
             **{f"group_{k}": v for k, v in coverage_stats(part, "group", len(answers)).items()}}
    for t in (fine, groups):
        t.insert(0, "field", field)
    return part[["field", "topic", "group"]], fine, groups, stats


if __name__ == "__main__":
    df = pd.read_csv(DATA)
    frags = pd.read_csv(FRAGMENTS_CSV, index_col="frag_id")
    emb = np.load(EMBEDDINGS_NPY)
    assert len(frags) == len(emb)

    assigned, fines, groups, stats = [], [], [], {}
    for field in RULES:
        a, f, g, s = describe_field(field, frags, emb, df)
        assigned.append(a); fines.append(f); groups.append(g); stats[field] = s
        print(f"{field}: {s}")

    pd.concat(assigned).sort_index().to_csv(FRAGMENT_TOPICS_CSV, index_label="frag_id")
    pd.concat(fines).to_csv(TOPICS_CSV, index=False)
    pd.concat(groups).to_csv(GROUPS_CSV, index=False)
    print("\n" + pd.DataFrame(stats).T.to_string())
