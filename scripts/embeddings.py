"""Step 2 of the roadmap: split the four open-ended answers into fragments and embed them.
Output: fragments.csv (row_id, field, fragment, original, short) and embeddings.npy
(one L2-normalised row per fragment, same order). `fragment` is the text that is embedded: the original piece
without template openings ("the student should ...", "to address these challenges ..."); `original` is the piece as written."""
import re
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from warc_categories import clean_text
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
CLEANED_CSV = ROOT / "data" / "processed" / "warc_session_reports_2023_2026_cleaned.csv"
EMBEDDINGS_NPY = ROOT / "data" / "intermediate" / "embeddings.npy"
FRAGMENTS_CSV = ROOT / "data" / "intermediate" / "fragments.csv"
INTERMEDIATE_DIR = ROOT / "data" / "intermediate"

DATA = CLEANED_CSV
FIELDS = ["activities_took_place", "reason_for_rating", "main_reason_for_challenges", "suggested_next_steps"]
MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SHORT_WORDS = 3   # pieces shorter than this are kept but flagged in the `short` column (no longer dropped)

# split on . ; , and the word "and"; a dot between digits (e.g. "4.5") is not a split point
SPLIT = re.compile(r"(?<!\d)\.|\.(?!\d)|[;,]|\band\b", flags=re.IGNORECASE)

# ── template openings, removed (repeatedly) from the start of a fragment ──
SUBJ = r"(?:(?:the|my|our|this|that) )?(?:students?|tutees?|writer|client|learner|s/?he|he/she|she/he|she|he|they|we|i)"
AUX = (r"(?:should|needs? to|has to|have to|had to|must|could|can|may|might|would|will|is|was|were|are|has|have|had"
       r"|seems? to|seemed to|appears? to|did|does|do|got to|ought to|is going to|wants? to|wanted to)")
ADV = r"(?:also|still|really|just|mainly|mostly|definitely|probably|perhaps|maybe|further|additionally|then|now|so)"
INTRO = (
    r"(?:to address (?:these|this|the|those|her|his|their|such)? ?(?:challenges?|issues?|problems?|difficult(?:y|ies))"
    r"|in (?:my|our) (?:opinion|view)|from my (?:point of view|perspective)|in (?:this|that|either|any|such a) case"
    r"|for this purpose|for that reason|in order to|as a result|in addition|in general|in the future|overall|moreover"
    r"|however|therefore|thus|firstly|secondly|thirdly|first|second|third|finally|lastly|furthermore|although|though"
    r"|(?:the |as a |as )?next steps?(?: (?:is|are|would be|will be|for (?:her|him|them|the student|the tutee)))?:?"
    r"|(?:the |her |his |their )?(?:main |biggest |primary |major |key )?(?:reason|challenge|problem|issue|difficulty)s?"
    r"(?: (?:for|of|behind) (?:the |her |his |their |these |this |such |that |the student'?s |the tutee'?s |student'?s )?"
    r"(?:challenges?|difficult(?:y|ies)|problems?|issues?|struggles?|rating|that|this|it)?)?"
    r"(?: for (?:the |this )?(?:student|tutee|her|him|them))?"
    r"(?: (?:that )?(?:the )?(?:student|tutee|she|he|they) (?:faced|had|has|faces|experienced))?"
    r"(?: (?:was|is|were|are|would be)(?: that| the fact that)?|:)"
    r"|(?:the )?main (?:reason|challenge)s? (?:for|of) (?:the |her |his |their |the student'?s |the tutee'?s )?challenges?"
    r"|(?:struggl\w+|had (?:a hard time|some trouble|trouble|some difficult(?:y|ies)|difficult(?:y|ies)|some problems?|problems?"
    r"|some issues|issues)|faced (?:some )?(?:challenges?|difficult(?:y|ies))) (?:with|in)"
    r"|(?:by|at|towards?) the end(?: of (?:the|our|this) session)?|which (?:made|makes|caused|causes) (?:it|her|him|them)"
    r"|because|since|as well as|as|to"
    r"|i (?:would |'d )?(?:think|believe|suggest|recommend|advise|feel|hope)(?: that)?"
    r"|(?:my |our )?(?:suggestions?|recommendations?|advice) (?:is|are|would be|will be)(?: that| to)?"
    r"|it (?:is|would be|will be|might be|may be|could be) (?:important|recommended|suggested|necessary|crucial|essential"
    r"|better|advisable|good|great|nice|helpful|beneficial|useful|wise)(?: for \w+)?(?: to| that| if)?"
    r"|(?:the |this |our )?session (?:was|went) (?:\w+ ){0,2}?(?:effective|productive|good|great|well|successful"
    r"|helpful|useful)(?: because| as| since| due to| for the following reasons?)"
    r")"
)
CLOSING = re.compile(r"\s*(?:was|were|is|are) (?:the |her |his )?main (?:reason|challenge)s?\b.*$", flags=re.IGNORECASE)
OPENING = re.compile(rf"^(?:(?:{INTRO}|{SUBJ}|{AUX}|{ADV})\b[\s:]*)+", flags=re.IGNORECASE)

# ── content check: a fragment with no word outside these lists carries no meaning ──
# sklearn's stop list also holds words that carry meaning in these answers ("keep going", "did very well", "find sources")
KEEP = {"nothing", "none", "never", "without", "enough", "well", "keep", "find", "detail", "show", "take", "give",
        "describe", "interest", "move", "back", "together", "alone", "full", "fill", "found", "system", "amount", "put",
        "see", "call", "less", "few"}
NEGATION = {"no", "not", "nothing", "none", "never", "without", "nor"}
PROBLEM = {"challenge", "challenges", "problem", "problems", "issue", "issues", "difficulty", "difficulties"}
FILLER = {
    "student", "students", "tutee", "tutees", "session", "sessions", "essay", "essays", "paper",
    "papers", "writing", "address", "addressing", "challenge", "challenges", "issue", "issues", "problem", "problems",
    "difficulty", "difficulties", "case", "purpose", "opinion", "think", "believe", "way", "ways", "order",
    "following", "reason", "reasons", "regard", "terms", "general", "lot", "thing", "things", "part", "parts",
    "work", "did", "does", "make", "get", "got", "need", "needs", "help", "really", "quite", "bit", "said",
    "mentioned", "like", "just", "able", "s", "t", "d", "ll",
}
NON_CONTENT = (set(ENGLISH_STOP_WORDS) - KEEP) | FILLER


def strip_opening(fragment):
    prev = None
    while fragment != prev:
        prev = fragment
        fragment = CLOSING.sub("", OPENING.sub("", fragment)).strip(" -–—:()\"'")
    return fragment


def has_content(fragment):
    """True if the fragment has a meaning word, or says there was no problem ('no challenges', 'not any issues')."""
    words = set(re.findall(r"[a-z]+", fragment.lower()))
    return bool(words - NON_CONTENT) or bool(words & NEGATION and words & PROBLEM)


def split_fragments(text):
    """(original piece, cleaned piece, is_short) triples. Pieces without content words after removing the opening
    ('to address these challenges', 'during the session') are dropped, so 'To address these challenges, practice'
    keeps only 'practice'. Short pieces (< SHORT_WORDS words) with content are kept ('practice', 'grammar', 'WARC'):
    the content check filters noise better than a word count, which dropped 'practice' in 'practice, work with tutors'."""
    if text is None:
        return []
    parts = [p.strip(" -–—:()\"'") for p in SPLIT.split(text)]
    pairs = [(p, strip_opening(p)) for p in parts if p]
    return [(o, c, len(o.split()) < SHORT_WORDS) for o, c in pairs if c and has_content(c)]


def build_fragments(df):
    rows = []
    for field in FIELDS:
        for row_id, answer in df[field].items():
            rows += [(row_id, field, clean, orig, short) for orig, clean, short in split_fragments(clean_text(answer))]
    return pd.DataFrame(rows, columns=["row_id", "field", "fragment", "original", "short"])


if __name__ == "__main__":
    df = pd.read_csv(DATA)
    frags = build_fragments(df)

    model = SentenceTransformer(MODEL)
    emb = model.encode(frags["fragment"].tolist(), batch_size=128, normalize_embeddings=True,
                       show_progress_bar=True, convert_to_numpy=True).astype(np.float32)

    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    frags.to_csv(FRAGMENTS_CSV, index_label="frag_id")
    np.save(EMBEDDINGS_NPY, emb)

    print(f"\n{len(df)} reports -> {len(frags)} fragments, embeddings {emb.shape}\n")
    summary = pd.DataFrame({
        "answers": [df[f].map(clean_text).notna().sum() for f in FIELDS],
        "answers_with_fragments": [frags.loc[frags.field == f, "row_id"].nunique() for f in FIELDS],
        "fragments": [(frags.field == f).sum() for f in FIELDS],
        "short_frags": [(frags.field == f).mul(frags.short).sum() for f in FIELDS],
        "opening_removed": [((frags.field == f) & (frags.fragment != frags.original)).sum() for f in FIELDS],
    }, index=FIELDS)
    summary["frags_per_answer"] = (summary.fragments / summary.answers_with_fragments).round(2)
    print(summary.to_string())
