.PHONY: setup data features notebooks all test clean

setup:
	uv sync --extra dev

# CSV.gz -> Parquet (src/credit_risk/ingest.py)
data:
	uv run python -m credit_risk.ingest

# feature table and reference table (src/credit_risk/features.py)
features: data
	uv run python -m credit_risk.features

# execute every notebook in order, saving the outputs
notebooks: features
	cd notebooks && for nb in [0-9]*.ipynb; do \
	    uv run jupyter nbconvert --to notebook --execute --inplace $$nb || exit 1; \
	done

# rebuild everything from data/raw/
all: setup notebooks test

test:
	uv run pytest -q

clean:
	rm -rf data/processed
