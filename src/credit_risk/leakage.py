"""Classification of every column of the accepted-loans table.

A model may only use information a lender has when it decides on the application.
Every column is placed in exactly one group; `tests/test_leakage.py` fails if a column
is unclassified, appears twice, or if a post-origination column reaches the features.
"""

IDENTIFIERS = ["id", "member_id", "url"]

# used to split train / validation / test in time, never as a feature
TIME_COLUMN = "issue_d"

# the raw material of the target
TARGET_SOURCE = "loan_status"

# outputs of Lending Club's own risk model: benchmark to beat, not features
BENCHMARK = ["grade", "sub_grade", "int_rate"]

# known only after the loan was granted: using them leaks the outcome
POST_ORIGINATION = {
    # repayment history
    "out_prncp": "principal still owed, depends on how the loan evolved",
    "out_prncp_inv": "same, investor share",
    "total_pymnt": "total paid so far, equals the outcome",
    "total_pymnt_inv": "same, investor share",
    "total_rec_prncp": "principal repaid so far, equals the outcome",
    "total_rec_int": "interest paid so far",
    "total_rec_late_fee": "late fees paid so far",
    "recoveries": "amounts recovered after charge-off",
    "collection_recovery_fee": "fee on recoveries after charge-off",
    "last_pymnt_d": "date of the last payment",
    "last_pymnt_amnt": "amount of the last payment",
    "next_pymnt_d": "date of the next scheduled payment",
    "last_credit_pull_d": "most recent credit pull after origination",
    "last_fico_range_high": "FICO score at the end of the loan's life",
    "last_fico_range_low": "FICO score at the end of the loan's life",
    "pymnt_plan": "payment plan put in place after the loan was granted",
    # hardship programs
    "hardship_flag": "hardship program granted after origination",
    "hardship_type": "hardship program",
    "hardship_reason": "hardship program",
    "hardship_status": "hardship program",
    "deferral_term": "hardship program",
    "hardship_amount": "hardship program",
    "hardship_start_date": "hardship program",
    "hardship_end_date": "hardship program",
    "payment_plan_start_date": "hardship program",
    "hardship_length": "hardship program",
    "hardship_dpd": "hardship program",
    "hardship_loan_status": "hardship program",
    "orig_projected_additional_accrued_interest": "hardship program",
    "hardship_payoff_balance_amount": "hardship program",
    "hardship_last_payment_amount": "hardship program",
    # debt settlement
    "debt_settlement_flag": "settlement negotiated after the borrower defaulted",
    "debt_settlement_flag_date": "debt settlement",
    "settlement_status": "debt settlement",
    "settlement_date": "debt settlement",
    "settlement_amount": "debt settlement",
    "settlement_percentage": "debt settlement",
    "settlement_term": "debt settlement",
}

# available at application time in principle, but not usable
NOT_USED = {
    "emp_title": "free text, thousands of distinct values",
    "desc": "free text, mostly empty",
    "title": "free text entered by the borrower",
    "funded_amnt": "set at funding, nearly identical to loan_amnt",
    "funded_amnt_inv": "set at funding, depends on investor demand",
    "policy_code": "public / non-public policy flag, not a borrower attribute",
    # joint applications and secondary applicant: empty on the modeling sample
    "annual_inc_joint": "joint application, empty on the modeling sample",
    "dti_joint": "joint application, empty on the modeling sample",
    "verification_status_joint": "joint application, empty on the modeling sample",
    "revol_bal_joint": "joint application, empty on the modeling sample",
    "sec_app_fico_range_low": "secondary applicant, empty on the modeling sample",
    "sec_app_fico_range_high": "secondary applicant, empty on the modeling sample",
    "sec_app_earliest_cr_line": "secondary applicant, empty on the modeling sample",
    "sec_app_inq_last_6mths": "secondary applicant, empty on the modeling sample",
    "sec_app_mort_acc": "secondary applicant, empty on the modeling sample",
    "sec_app_open_acc": "secondary applicant, empty on the modeling sample",
    "sec_app_revol_util": "secondary applicant, empty on the modeling sample",
    "sec_app_open_act_il": "secondary applicant, empty on the modeling sample",
    "sec_app_num_rev_accts": "secondary applicant, empty on the modeling sample",
    "sec_app_chargeoff_within_12_mths": "secondary applicant, empty on the modeling sample",
    "sec_app_collections_12_mths_ex_med": "secondary applicant, empty on the modeling sample",
    "sec_app_mths_since_last_major_derog": "secondary applicant, empty on the modeling sample",
    # bureau fields almost empty on the modeling sample (about 98 % missing)
    "open_acc_6m": "about 98 % missing on the modeling sample",
    "open_act_il": "about 98 % missing on the modeling sample",
    "open_il_12m": "about 98 % missing on the modeling sample",
    "open_il_24m": "about 98 % missing on the modeling sample",
    "mths_since_rcnt_il": "about 98 % missing on the modeling sample",
    "total_bal_il": "about 98 % missing on the modeling sample",
    "il_util": "about 98 % missing on the modeling sample",
    "open_rv_12m": "about 98 % missing on the modeling sample",
    "open_rv_24m": "about 98 % missing on the modeling sample",
    "max_bal_bc": "about 98 % missing on the modeling sample",
    "all_util": "about 98 % missing on the modeling sample",
    "inq_fi": "about 98 % missing on the modeling sample",
    "total_cu_tl": "about 98 % missing on the modeling sample",
    "inq_last_12m": "about 98 % missing on the modeling sample",
}

# known when the application is received (audited column by column in notebook 00)
APPLICATION = [
    "loan_amnt",
    "term",
    "installment",
    "emp_length",
    "home_ownership",
    "annual_inc",
    "verification_status",
    "purpose",
    "zip_code",
    "addr_state",
    "dti",
    "delinq_2yrs",
    "earliest_cr_line",
    "fico_range_low",
    "fico_range_high",
    "inq_last_6mths",
    "mths_since_last_delinq",
    "mths_since_last_record",
    "open_acc",
    "pub_rec",
    "revol_bal",
    "revol_util",
    "total_acc",
    "initial_list_status",
    "collections_12_mths_ex_med",
    "mths_since_last_major_derog",
    "application_type",
    "acc_now_delinq",
    "tot_coll_amt",
    "tot_cur_bal",
    "total_rev_hi_lim",
    "acc_open_past_24mths",
    "avg_cur_bal",
    "bc_open_to_buy",
    "bc_util",
    "chargeoff_within_12_mths",
    "delinq_amnt",
    "mo_sin_old_il_acct",
    "mo_sin_old_rev_tl_op",
    "mo_sin_rcnt_rev_tl_op",
    "mo_sin_rcnt_tl",
    "mort_acc",
    "mths_since_recent_bc",
    "mths_since_recent_bc_dlq",
    "mths_since_recent_inq",
    "mths_since_recent_revol_delinq",
    "num_accts_ever_120_pd",
    "num_actv_bc_tl",
    "num_actv_rev_tl",
    "num_bc_sats",
    "num_bc_tl",
    "num_il_tl",
    "num_op_rev_tl",
    "num_rev_accts",
    "num_rev_tl_bal_gt_0",
    "num_sats",
    "num_tl_120dpd_2m",
    "num_tl_30dpd",
    "num_tl_90g_dpd_24m",
    "num_tl_op_past_12m",
    "pct_tl_nvr_dlq",
    "percent_bc_gt_75",
    "pub_rec_bankruptcies",
    "tax_liens",
    "tot_hi_cred_lim",
    "total_bal_ex_mort",
    "total_bc_limit",
    "total_il_high_credit_limit",
    "disbursement_method",
]


def excluded_columns() -> set[str]:
    """Every column that is not a candidate feature."""
    return (
        set(IDENTIFIERS)
        | {TIME_COLUMN, TARGET_SOURCE}
        | set(BENCHMARK)
        | set(POST_ORIGINATION)
        | set(NOT_USED)
    )


def application_columns() -> list[str]:
    """Candidate features: columns a lender knows at application time."""
    return list(APPLICATION)


def all_classified() -> list[str]:
    """Every classified column, one entry per column."""
    return sorted(excluded_columns() | set(APPLICATION))
