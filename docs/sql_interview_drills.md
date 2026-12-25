# SQL interview drills

Eighteen questions written on this project's data, in the style of data scientist and analyst interviews: aggregation, window functions, CTEs, joins, conditional aggregation, percentiles. Solutions are in [`sql_interview_solutions.md`](sql_interview_solutions.md). Try each one before looking, and run it in DuckDB.

## Tables

After `make features`, these views are created by `credit_risk.features.register_views`:

| Table | What it is |
|---|---|
| `loans` | accepted loans, one row per loan, all 151 raw columns (`id`, `issue_d`, `term`, `loan_status`, `grade`, `sub_grade`, `int_rate`, `funded_amnt`, `addr_state`, `annual_inc`, `dti`, `fico_range_low`, ...) |
| `mature` | the loans that have reached the end of their term by 31 December 2018, with `target` (1 = charged off, 0 = fully paid, NULL = unknown) |
| `features` | the application-time variables plus `target` and `is_mature` |
| `'data/processed/rejected.parquet'` | rejected applications: `amount_requested`, `application_date`, `risk_score`, `dti`, `state`, `emp_length` |

## Questions

**Q1.** What is the default rate by grade, for 36-month mature loans, with the number of loans?

**Q2.** For each `loan_status`, give the number of loans and its share of all loans, in one query.

**Q3.** For each grade, which purpose has the highest default rate among purposes with at least 500 loans?

**Q4.** Number of loans issued by month in 2015, with the change from the previous month (absolute and in percent).

**Q5.** Cumulative funded amount by issue month, over all years.

**Q6.** Default rate by decile of income for 36-month mature loans, using `NTILE`.

**Q7.** Default rate by grade in columns, one column per term (36 and 60), in a single row per grade.

**Q8.** Check that `id` is a unique key of `loans`: return the number of rows, the number of distinct ids, and the number of ids that appear more than once.

**Q9.** The three largest loans of each state, with their rank.

**Q10.** Sub-grades for which the average interest rate is lower than the observed default rate (36-month mature loans).

**Q11.** Median and 90th percentile of the annual income by grade.

**Q12.** Correlation between FICO score and the target, and between DTI and the target, in one query.

**Q13.** Share of loans in each FICO band (below 680, 680 to 719, 720 and above) for each issue year.

**Q14.** Acceptance rate by state (accepted over accepted plus rejected) in 2015, for states with at least 10,000 applications, sorted from the lowest.

**Q15.** Rejected applications for which a loan of the same amount in the same state was accepted in the same year: count them by year. (Join on state, year and amount.)

**Q16.** Months in which the default rate of that month's loans rose for three months in a row (36-month mature loans issued in 2013 to 2015).

**Q17.** For each issue year, the default rate among loans of each employment length, keeping only the employment length with the highest default rate.

**Q18.** The three-month moving average of the monthly default rate of 36-month mature loans, 2013 to 2015.
