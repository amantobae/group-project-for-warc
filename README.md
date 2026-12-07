# WARC group project

## Requirements

- Python 3.12+
- Packages from [`requirements.txt`](requirements.txt)

## How to run

Clone the repository and install the packages:

```bash
git clone git@github.com:amantobae/group-project.git
cd group-project
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Run the scripts from the project root, in this order:

```bash
python scripts/data_cleaning.py         # raw Google Forms exports -> cleaned CSV
python scripts/warc_visualizations.py   # figures 01-05 (figures/exploratory/)
python scripts/embeddings.py            # answer fragments and their embeddings
python scripts/clustering.py            # topics for each field
python scripts/option_coverage.py       # coverage of the checkbox options
python scripts/evaluate_validation.py   # agreement, coverage, precision / recall
python scripts/final_figures.py         # figures 10-13 (figures/final/)
python scripts/cluster_figures.py       # figures 14-17 (figures/final/)
```

The first run of `embeddings.py` downloads the `all-MiniLM-L6-v2` model, so it needs an internet connection.

`make_topic_mapping.py` and `make_validation_sheets.py` are not needed: their outputs are already in the repository and
labelled. Do not run them with `--force`, it overwrites the labels.
