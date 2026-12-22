.PHONY: setup data test clean

setup:
	uv sync --extra dev

# Convert raw CSV.gz -> Parquet (src/credit_risk/ingest.py, written by you)
data:
	uv run python -m credit_risk.ingest

test:
	uv run pytest -q

clean:
	rm -rf data/processed
