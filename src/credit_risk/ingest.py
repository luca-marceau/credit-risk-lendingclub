"""Convert the raw Lending Club CSV.gz files to Parquet (run once: `make data`).

Design choices
- Types are inferred by scanning the WHOLE file (sample_size=-1), not a sample.
- `id` is forced to text: it is an identifier, not a quantity.
- The accepted file ends with footer lines ("Total amount funded in policy code ...")
  that are not loans. They are excluded here (non-numeric id) and counted.
- No business cleaning here (impossible values, target, censoring): see notebook 00.
"""
import time

from credit_risk.db import PROCESSED, RAW, connect

ACCEPTED_CSV = RAW / "accepted_2007_to_2018Q4.csv.gz"
REJECTED_CSV = RAW / "rejected_2007_to_2018Q4.csv.gz"
ACCEPTED_PQ = PROCESSED / "accepted.parquet"
REJECTED_PQ = PROCESSED / "rejected.parquet"

# Dates are stored like "Dec-2015" -> first day of that month.
DATE_COLS = ["issue_d", "earliest_cr_line", "last_pymnt_d", "next_pymnt_d", "last_credit_pull_d"]


def _date_replace() -> str:
    return ", ".join(f"strptime({c}, '%b-%Y')::DATE AS {c}" for c in DATE_COLS)


def ingest_accepted(con) -> dict:
    src = f"read_csv('{ACCEPTED_CSV}', sample_size=-1, types={{'id': 'VARCHAR'}})"
    n_raw = con.execute(f"SELECT count(*) FROM {src}").fetchone()[0]
    con.execute(f"""
        COPY (
            SELECT * REPLACE (
                {_date_replace()},
                CAST(regexp_extract(term, '(\\d+)', 1) AS INTEGER) AS term
            )
            FROM {src}
            WHERE regexp_matches(id, '^[0-9]+$')
        ) TO '{ACCEPTED_PQ}' (FORMAT parquet, COMPRESSION zstd)
    """).fetchall()
    n_kept = con.execute(f"SELECT count(*) FROM '{ACCEPTED_PQ}'").fetchone()[0]
    return {"raw_rows": n_raw, "kept": n_kept, "dropped": n_raw - n_kept}


def ingest_rejected(con) -> dict:
    src = f"read_csv('{REJECTED_CSV}', sample_size=-1)"
    n_raw = con.execute(f"SELECT count(*) FROM {src}").fetchone()[0]
    con.execute(f"""
        COPY (
            SELECT
                "Amount Requested"                                   AS amount_requested,
                CAST("Application Date" AS DATE)                     AS application_date,
                "Loan Title"                                         AS loan_title,
                "Risk_Score"                                         AS risk_score,
                TRY_CAST(replace("Debt-To-Income Ratio", '%', '') AS DOUBLE) AS dti,
                "Zip Code"                                           AS zip_code,
                "State"                                              AS state,
                "Employment Length"                                  AS emp_length,
                "Policy Code"                                        AS policy_code
            FROM {src}
        ) TO '{REJECTED_PQ}' (FORMAT parquet, COMPRESSION zstd)
    """).fetchall()
    n_kept = con.execute(f"SELECT count(*) FROM '{REJECTED_PQ}'").fetchone()[0]
    return {"raw_rows": n_raw, "kept": n_kept, "dropped": n_raw - n_kept}


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    con = connect()
    for name, fn, pq in [("accepted", ingest_accepted, ACCEPTED_PQ),
                         ("rejected", ingest_rejected, REJECTED_PQ)]:
        t = time.time()
        stats = fn(con)
        ncols = len(con.execute(f"DESCRIBE SELECT * FROM '{pq}'").fetchall())
        print(f"{name}: {stats} | {ncols} columns | {pq.stat().st_size / 1e6:.0f} MB "
              f"| {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
