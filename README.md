# Turning 5,500 free-text tutor reports into a checkbox form

**An NLP project: finding categories without labels and checking them.** We used sentence embeddings and topic clustering to find what university writing tutors actually write in their session reports. From that we designed checkbox lists that cover **91–95%** of real answers, so four free-text questions can become a form that takes seconds to fill in and can be analysed straight away.

`Python` · `pandas` · `sentence-transformers` · `BERTopic` (UMAP + HDBSCAN) · `scikit-learn` · `matplotlib` · inter-annotator agreement (Cohen's kappa)

---

## The problem

At the university's Writing and Academic Resource Center (WARC), tutors fill in a report after every session. Four questions on the report are open text:

- What did you do in the session?
- Why did you give this effectiveness rating?
- What was the main reason for the student's challenges?
- What should the student do next?

Three years of these reports (**5,495 answers per question**, Fall 2023 – Spring 2026) held useful information, but nobody could analyse it at scale. The center wanted to replace the open questions with checkboxes. The open question was *which* checkboxes.

There were no labels, so this is **not a classification task**. The work was to find the categories in the data and then prove that they cover the answers.

## Approach

```
10 Google Forms exports
   │  clean & merge (pandas)
   ▼
5,495 reports × 4 open-text fields
   │  split answers into fragments, remove template phrases
   ▼
sentence embeddings (all-MiniLM-L6-v2)
   │  BERTopic: UMAP → HDBSCAN, separately per field
   ▼
fine-grained topics
   │  map topics to options by hand, prune with a greedy coverage curve
   ▼
7–11 checkbox options per question
   │  validate: two annotators label a stratified sample by a written codebook
   ▼
coverage, agreement (kappa), precision / recall of the automatic pipeline
```

Key decisions:

- **Fragments, not whole answers.** One answer often mixes several ideas ("we built an outline and fixed citations"), so each answer is split before clustering, and one answer can get several options.
- **A baseline first, then something better.** A first version used hand-written regex rules. Their categories were invented rather than found, and they gave false positives, so they were replaced by clustering.
- **Coverage measured per answer.** Options overlap: about half of the answers fit more than one. So coverage is the share of answers with *at least one* matching option, and the option lists were pruned with a greedy set-cover curve.
- **No overlap with the existing form.** The form already asks *what* the session focused on (thesis, structure…). The "activities" list was rebuilt to ask *how* the tutor worked, which removed duplicate options.
- **Validation over trust.** Shares of options come from a labelled, stratified sample, not from the clustering. The automatic pipeline is evaluated against that sample.

## Results

| Question | Options | Coverage (annotator A / B) | Agreement (mean kappa) |
|---|---|---|---|
| Activities | 7 | 94.4% / 92.6% | 0.81 |
| Reason for rating | 7 | 94.3% / 95.0% | 0.90 |
| Challenges | 11 | 93.6% / 94.9% | 0.94 |
| Next steps | 8 | 90.8% / 93.7% | 0.88 |

![Coverage by field](figures/final/10_coverage_by_field.png)

Findings for the center:

- **Low ratings have a few clear reasons:** a passive student (mean rating 3.71), lack of time or lateness (3.92), and low effort or reliance on AI (4.29), against an overall mean of 4.65.
- **Not knowing the essay genre** (argumentative, literature review…) is a separate challenge in about 8% of sessions, so it got its own checkbox.
- **19–22% of rating explanations explain nothing** ("the session went well"). This raises the question of whether that field belongs on the form at all.

The proposed form is in [`final_form.md`](final_form.md).

![Cluster map: main reason for challenges](figures/final/16_clusters_main_reason_for_challenges.png)

## Limitations

- Both validation annotators were **LLM instances (Claude), not humans**, so agreement is probably inflated. A human-labelled sample is the obvious next step.
- The automatic pipeline (cluster → option) reaches only **0.55–0.74 precision/recall** against the labelled sample. It is good enough to *discover* categories but not to relabel old reports. A supervised classifier would be needed for that.
- The validation sample has 100 answers per question, so the shares of rare options (2–5%) are rough.

## Repository

```
data/raw/            Google Forms exports
data/processed/      cleaned dataset
scripts/             full pipeline (see "How to run")
results/             topics and the topic → option mapping
validation/          annotation sheets and the labelling codebook (CODEBOOK.md)
figures/exploratory/ first look at the data (regex baseline)
figures/final/       coverage, option shares, kappa, ratings, cluster maps
final_form.md        proposed new form
```

## How to run

Requires Python 3.12+.

```bash
git clone git@github.com:amantobae/group-project.git
cd group-project
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Run the scripts from the project root, in this order:

```bash
python scripts/data_cleaning.py         # raw exports -> cleaned CSV
python scripts/warc_visualizations.py   # exploratory figures 01-05
python scripts/embeddings.py            # fragments + embeddings (downloads the model on first run)
python scripts/clustering.py            # BERTopic topics for each field
python scripts/option_coverage.py       # coverage of the checkbox options
python scripts/evaluate_validation.py   # kappa, coverage, precision / recall
python scripts/final_figures.py         # figures 10-13
python scripts/cluster_figures.py       # figures 14-17
```

`embeddings.py` and `clustering.py` are the slow steps. Their outputs are not stored in git.

`make_topic_mapping.py` and `make_validation_sheets.py` are not needed: their outputs are already in the repository and labelled by hand. Running them with `--force` overwrites the labels.
