# Credit Risk Modeling — Lending Club

> *If I were Lending Club, which loans would I accept, and at what rate?*

Work in progress. Results will be added once the notebooks produce them.

## Data

[Lending Club loan data](https://www.kaggle.com/datasets/wordsforthewise/lending-club)
(Kaggle, `wordsforthewise/lending-club`), license **CC0: Public Domain**.
Raw files are **not** redistributed: download them yourself and place them in `data/raw/`:

- `accepted_2007_to_2018Q4.csv.gz` (required)
- `rejected_2007_to_2018Q4.csv.gz` (optional, used for the selection-bias discussion)

Scope: US consumer loans, 2007–2018, accepted loans only for modeling.

## Reproduce

Prerequisites: [`uv`](https://docs.astral.sh/uv/) and, on macOS, `brew install libomp` (needed by LightGBM).

```
make setup   # create .venv, install dependencies
make data    # CSV.gz -> Parquet in data/processed/
make test    # pytest
```
