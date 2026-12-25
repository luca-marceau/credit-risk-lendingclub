# Data dictionary (main columns)

Source: Lending Club accepted loans 2007-2018 (Kaggle, CC0). One row is one loan, 151 columns. The full classification of every column (application-time, post-origination, benchmark, not used) lives in `src/credit_risk/leakage.py`. This table covers the main ones, with meanings following Lending Club's own documentation.

## Application-time candidates (usable as features)

| Column | Meaning |
|---|---|
| `loan_amnt` | Amount of the loan applied for, in dollars |
| `term` | Number of monthly payments: 36 or 60 |
| `installment` | Monthly payment owed by the borrower |
| `emp_length` | Employment length, from `< 1 year` to `10+ years` |
| `home_ownership` | `RENT`, `OWN`, `MORTGAGE` or `OTHER` |
| `annual_inc` | Self-reported annual income |
| `verification_status` | Whether the income was verified |
| `purpose` | Reason for the loan chosen by the borrower |
| `zip_code`, `addr_state` | First three digits of the postcode and the state |
| `dti` | Monthly debt payments divided by monthly income, in percent |
| `delinq_2yrs` | Number of 30+ days past-due incidences in the last two years |
| `earliest_cr_line` | Month the borrower's first credit line was opened |
| `fico_range_low`, `fico_range_high` | FICO score range at application |
| `inq_last_6mths` | Credit inquiries in the last six months |
| `mths_since_last_delinq`, `mths_since_last_record` | Months since the last delinquency or public record (empty if none) |
| `open_acc`, `total_acc` | Open credit lines, total credit lines |
| `pub_rec`, `pub_rec_bankruptcies` | Derogatory public records, bankruptcies |
| `revol_bal`, `revol_util` | Revolving balance and utilization of the revolving credit limit |
| `mort_acc` | Number of mortgage accounts (empty for loans issued before 2012) |

## Time, target and benchmark

| Column | Role |
|---|---|
| `issue_d` | Month the loan was funded; used to split train, validation and test, never as a feature |
| `loan_status` | Current status; source of the target (`Fully Paid` = 0, `Charged Off` = 1, see notebook 00) |
| `grade`, `sub_grade`, `int_rate` | Output of Lending Club's own risk model; used as the benchmark to beat, not as features |

## Post-origination (leakage, excluded)

`total_pymnt`, `total_rec_prncp`, `total_rec_int`, `recoveries`, `collection_recovery_fee`, `out_prncp`, `last_pymnt_d`, `last_pymnt_amnt`, `last_credit_pull_d`, `last_fico_range_high`, `last_fico_range_low`, `pymnt_plan`, and every `hardship_*` and `settlement_*` column. They describe how the loan evolved after it was granted.

## Variables built for the model (notebook 02)

| Variable | Definition |
|---|---|
| `payment_to_income` | `installment` / (`annual_inc` / 12) |
| `loan_to_income` | `loan_amnt` / `annual_inc` |
| `revol_bal_to_income` | `revol_bal` / `annual_inc` |
| `fico_mean` | mean of `fico_range_low` and `fico_range_high` |
| `credit_history_years` | months between `earliest_cr_line` and `issue_d`, divided by 12 |
| `emp_length_years` | `< 1 year` = 0, `10+ years` = 10, otherwise the number; empty stays empty |
| `emp_length_missing` | 1 if `emp_length` is empty |
| `has_delinq`, `has_public_record`, `has_major_derog` | 1 if the matching `mths_since_...` column is not empty |

Not used in the model on purpose: `addr_state` and `zip_code` (geographic proxy for protected characteristics, analysed in notebook 11), and `term` (the model is fitted on 36-month loans).

## Files written by the pipeline (`data/processed/`, not tracked by git)

| File | Content |
|---|---|
| `accepted.parquet`, `rejected.parquet` | the two raw files converted to typed Parquet (`make data`) |
| `features.parquet` | one row per accepted loan with the application-time variables, `target`, `is_mature` (`make features`) |
| `reference.parquet` | grade, sub-grade, interest rate and repayment figures, for benchmarks and economics only |
| `predictions/*.parquet` | predictions of the benchmark, scorecard and LightGBM (raw and calibrated), written by notebooks 04-06 |
| `models/*.joblib` | the scorecard and the LightGBM model |
