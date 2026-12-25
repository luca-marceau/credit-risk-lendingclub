"""Feature table built from the accepted-loans Parquet file (run by `make features`).

Two tables are written to data/processed/:
- features.parquet : id, issue_d, term, is_mature, target and the model features.
  Only columns a lender knows at application time end up here (see leakage.py).
- reference.parquet: benchmark columns (Lending Club's grade and rate) and the repayment
  columns needed to measure profit. These never go into a model.
"""
from credit_risk import leakage
from credit_risk.db import PROCESSED, connect

FEATURES_PQ = PROCESSED / "features.parquet"
REFERENCE_PQ = PROCESSED / "reference.parquet"

# extraction date assumed from the file name (2018Q4), see notebook 00
EXTRACTION_DATE = "2018-12-31"

# columns taken as they are from the raw table
RAW_NUMERIC = [
    "loan_amnt", "installment", "annual_inc", "dti", "delinq_2yrs", "inq_last_6mths",
    "mths_since_last_delinq", "mths_since_last_record", "mths_since_last_major_derog",
    "open_acc", "pub_rec", "revol_bal", "revol_util", "total_acc",
    "collections_12_mths_ex_med", "acc_now_delinq", "tot_coll_amt", "tot_cur_bal",
    "total_rev_hi_lim", "acc_open_past_24mths", "avg_cur_bal", "bc_open_to_buy", "bc_util",
    "mo_sin_old_il_acct", "mo_sin_old_rev_tl_op", "mo_sin_rcnt_rev_tl_op", "mo_sin_rcnt_tl",
    "mort_acc", "mths_since_recent_bc", "mths_since_recent_inq", "num_accts_ever_120_pd",
    "num_actv_bc_tl", "num_rev_accts", "num_tl_op_past_12m", "pct_tl_nvr_dlq",
    "percent_bc_gt_75", "pub_rec_bankruptcies", "tax_liens", "tot_hi_cred_lim",
    "total_bal_ex_mort", "total_bc_limit",
]
DERIVED_NUMERIC = [
    "payment_to_income", "loan_to_income", "fico_mean", "credit_history_years",
    "emp_length_years", "revol_bal_to_income", "has_delinq", "has_public_record",
    "has_major_derog", "emp_length_missing",
]
NUMERIC = RAW_NUMERIC + DERIVED_NUMERIC
CATEGORICAL = ["home_ownership", "verification_status", "purpose", "initial_list_status"]
FEATURES = NUMERIC + CATEGORICAL

# derived from application-time columns; fico_range_* and earliest_cr_line are folded into
# fico_mean and credit_history_years, emp_length into emp_length_years
BUILT_FROM = ["fico_range_low", "fico_range_high", "earliest_cr_line", "emp_length"]

# deliberately left out although available at application time
LEFT_OUT = {
    "addr_state": "geography can act as a proxy for protected attributes; analysed in notebook 11",
    "zip_code": "same reason, and too many distinct values",
    "term": "the model is fitted on 36-month loans only",
}

TARGET_SQL = f"""
    CASE loan_status
        WHEN 'Fully Paid'                                          THEN 0
        WHEN 'Does not meet the credit policy. Status:Fully Paid'  THEN 0
        WHEN 'Charged Off'                                         THEN 1
        WHEN 'Does not meet the credit policy. Status:Charged Off' THEN 1
    END
"""


def _features_query() -> str:
    raw = ",\n        ".join(RAW_NUMERIC)
    cat = ",\n        ".join(CATEGORICAL)
    return f"""
    SELECT
        id,
        issue_d,
        term,
        issue_d + to_months(term) <= DATE '{EXTRACTION_DATE}' AS is_mature,
        {TARGET_SQL} AS target,
        {raw},
        -- ratios: payment and loan size against income (NULL when income is not positive)
        CASE WHEN annual_inc > 0 THEN installment / (annual_inc / 12.0) END AS payment_to_income,
        CASE WHEN annual_inc > 0 THEN loan_amnt / annual_inc END           AS loan_to_income,
        CASE WHEN annual_inc > 0 THEN revol_bal / annual_inc END           AS revol_bal_to_income,
        (fico_range_low + fico_range_high) / 2.0                           AS fico_mean,
        date_diff('month', earliest_cr_line, issue_d) / 12.0               AS credit_history_years,
        CASE
            WHEN emp_length IS NULL        THEN NULL
            WHEN emp_length LIKE '< 1%'    THEN 0
            WHEN emp_length LIKE '10+%'    THEN 10
            ELSE CAST(regexp_extract(emp_length, '(\\d+)', 1) AS INTEGER)
        END                                                                AS emp_length_years,
        -- NULL on the 'months since' columns means the event never happened
        (mths_since_last_delinq IS NOT NULL)::INTEGER                      AS has_delinq,
        (mths_since_last_record IS NOT NULL)::INTEGER                      AS has_public_record,
        (mths_since_last_major_derog IS NOT NULL)::INTEGER                 AS has_major_derog,
        (emp_length IS NULL)::INTEGER                                      AS emp_length_missing,
        {cat}
    FROM 'data/processed/accepted.parquet'
    """


REFERENCE_QUERY = """
    SELECT
        id, issue_d, term, loan_status, grade, sub_grade, int_rate, funded_amnt,
        total_pymnt, total_rec_prncp, recoveries, collection_recovery_fee, last_pymnt_d
    FROM 'data/processed/accepted.parquet'
"""


def register_views(con) -> None:
    """Create the SQL views shared by the analysis notebooks.

    loans     : the accepted-loans table as it comes out of ingestion
    mature    : loans whose term has elapsed before the extraction date, with the 0/1 `target`
                (NULL when the outcome is unknown)
    features  : the feature table
    reference : benchmark and repayment columns
    """
    con.execute("CREATE OR REPLACE VIEW loans AS SELECT * FROM 'data/processed/accepted.parquet'")
    con.execute(f"""
        CREATE OR REPLACE VIEW mature AS
        SELECT *, {TARGET_SQL} AS target
        FROM loans
        WHERE issue_d + to_months(term) <= DATE '{EXTRACTION_DATE}'
    """)
    con.execute("CREATE OR REPLACE VIEW features AS SELECT * FROM 'data/processed/features.parquet'")
    con.execute("CREATE OR REPLACE VIEW reference AS SELECT * FROM 'data/processed/reference.parquet'")


def build_features() -> dict:
    """Write features.parquet and reference.parquet; return basic counts."""
    con = connect()
    con.execute(f"COPY ({_features_query()}) TO '{FEATURES_PQ}' (FORMAT parquet, COMPRESSION zstd)").fetchall()
    con.execute(f"COPY ({REFERENCE_QUERY}) TO '{REFERENCE_PQ}' (FORMAT parquet, COMPRESSION zstd)").fetchall()
    n, n_cols = con.execute(f"SELECT count(*) FROM '{FEATURES_PQ}'").fetchone()[0], len(
        con.execute(f"DESCRIBE SELECT * FROM '{FEATURES_PQ}'").fetchall())
    return {"rows": n, "columns": n_cols}


def source_columns() -> set[str]:
    """Raw columns the feature table reads: all must be application-time columns."""
    return set(RAW_NUMERIC) | set(CATEGORICAL) | set(BUILT_FROM) | {"annual_inc", "installment", "loan_amnt"}


def check_no_leakage() -> None:
    bad = source_columns() - set(leakage.APPLICATION)
    if bad:
        raise ValueError(f"not application-time columns: {sorted(bad)}")


if __name__ == "__main__":
    check_no_leakage()
    print(build_features())
