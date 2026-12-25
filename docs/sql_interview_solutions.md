# SQL interview solutions

Queries for the drills in [`sql_interview_drills.md`](sql_interview_drills.md), written for DuckDB. Every query below is run by `tests/test_sql_solutions.py`, so they work on the project tables. Each solution is followed by a short note on the point being tested.

### Q1

```sql
SELECT grade,
       count(*)                       AS n_loans,
       round(100 * avg(target), 2)    AS default_rate_pct
FROM mature
WHERE term = 36 AND target IS NOT NULL
GROUP BY grade
ORDER BY grade;
```

`avg(target)` ignores NULLs, which is the reason why unknown outcomes were set to NULL and not to 0. The explicit filter makes the count consistent with the average.

### Q2

```sql
SELECT loan_status,
       count(*)                                    AS n_loans,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS share_pct
FROM loans
GROUP BY loan_status
ORDER BY n_loans DESC;
```

A window function is evaluated after `GROUP BY`, so it can add up the group counts. `100.0` avoids integer division in other databases.

### Q3

```sql
WITH rates AS (
    SELECT grade, purpose, count(*) AS n_loans, avg(target) AS default_rate
    FROM mature
    WHERE term = 36 AND target IS NOT NULL
    GROUP BY grade, purpose
    HAVING count(*) >= 500
)
SELECT grade, purpose, n_loans, round(100 * default_rate, 2) AS default_rate_pct
FROM (
    SELECT *, rank() OVER (PARTITION BY grade ORDER BY default_rate DESC) AS rnk
    FROM rates
)
WHERE rnk = 1
ORDER BY grade;
```

Top one per group: a window function with `PARTITION BY`, then a filter on the rank. `HAVING` removes small groups before ranking, otherwise a purpose with five loans could win. `rank` keeps ties, `row_number` would not.

### Q4

```sql
WITH monthly AS (
    SELECT date_trunc('month', issue_d) AS month, count(*) AS n_loans
    FROM loans
    WHERE issue_d BETWEEN DATE '2015-01-01' AND DATE '2015-12-31'
    GROUP BY 1
)
SELECT month, n_loans,
       n_loans - lag(n_loans) OVER (ORDER BY month)                                   AS change,
       round(100.0 * (n_loans - lag(n_loans) OVER (ORDER BY month))
             / lag(n_loans) OVER (ORDER BY month), 1)                                 AS change_pct
FROM monthly
ORDER BY month;
```

`lag` gives the previous row in the window order; the first month has no previous value and returns NULL, which is the right answer. A named window (`WINDOW w AS (...)`) shortens the repeated clauses.

### Q5

```sql
WITH monthly AS (
    SELECT date_trunc('month', issue_d) AS month, sum(funded_amnt) AS funded
    FROM loans
    GROUP BY 1
)
SELECT month, funded,
       sum(funded) OVER (ORDER BY month) AS cumulative_funded
FROM monthly
ORDER BY month;
```

A running total is `SUM() OVER (ORDER BY ...)`. The default frame with an `ORDER BY` runs from the start to the current row. Aggregating by month first matters: a running total over loans would break ties between loans of the same month arbitrarily.

### Q6

```sql
WITH d AS (
    SELECT annual_inc, target,
           ntile(10) OVER (ORDER BY annual_inc) AS decile
    FROM mature
    WHERE term = 36 AND target IS NOT NULL AND annual_inc IS NOT NULL
)
SELECT decile,
       min(annual_inc)               AS min_income,
       max(annual_inc)               AS max_income,
       count(*)                      AS n_loans,
       round(100 * avg(target), 2)   AS default_rate_pct
FROM d
GROUP BY decile
ORDER BY decile;
```

`ntile(10)` cuts the ordered rows into ten groups of nearly the same size. Equal values can fall in two different deciles, which is why the min and max of each decile are shown.

### Q7

```sql
SELECT grade,
       round(100 * avg(target) FILTER (WHERE term = 36), 2) AS default_36m_pct,
       round(100 * avg(target) FILTER (WHERE term = 60), 2) AS default_60m_pct
FROM mature
WHERE target IS NOT NULL
GROUP BY grade
ORDER BY grade;
```

Conditional aggregation: `FILTER (WHERE ...)` (or `CASE WHEN` in other databases) turns rows into columns without a `PIVOT`.

### Q8

```sql
SELECT count(*)                                                            AS n_rows,
       count(DISTINCT id)                                                  AS n_distinct_ids,
       (SELECT count(*) FROM (SELECT id FROM loans GROUP BY id HAVING count(*) > 1)) AS n_duplicated_ids
FROM loans;
```

The two counts are equal and the last column is 0 when `id` is a key. The subquery shows `HAVING` filtering groups after aggregation. A uniqueness check should always come before a join, since a duplicated key silently multiplies rows.

### Q9

```sql
SELECT addr_state, id, funded_amnt, rnk
FROM (
    SELECT addr_state, id, funded_amnt,
           row_number() OVER (PARTITION BY addr_state ORDER BY funded_amnt DESC, id) AS rnk
    FROM loans
)
WHERE rnk <= 3
ORDER BY addr_state, rnk;
```

Top N per group with `row_number`. Many loans have the same amount (the maximum is 40,000), so a tie-breaker (`id`) is needed to make the result deterministic, and `row_number` always returns exactly three rows per state, where `rank` could return more.

### Q10

```sql
SELECT sub_grade,
       round(avg(int_rate), 2)           AS avg_rate_pct,
       round(100 * avg(target), 2)       AS default_rate_pct
FROM mature
WHERE term = 36 AND target IS NOT NULL
GROUP BY sub_grade
HAVING avg(int_rate) < 100 * avg(target)
ORDER BY sub_grade;
```

`HAVING` can compare two aggregates. Units differ (a rate in percent and a fraction), so one side is multiplied by 100. A default rate above the rate charged does not mean a loss: part of the balance is repaid before the default and part is recovered after.

### Q11

```sql
SELECT grade,
       median(annual_inc)                         AS median_income,
       quantile_cont(annual_inc, 0.9)             AS p90_income
FROM loans
WHERE annual_inc IS NOT NULL
GROUP BY grade
ORDER BY grade;
```

For a skewed variable such as income the median is more informative than the mean. `quantile_cont` interpolates between values, `quantile_disc` returns an observed value.

### Q12

```sql
SELECT round(corr(fico_range_low, target), 3) AS corr_fico_target,
       round(corr(dti, target), 3)            AS corr_dti_target
FROM mature
WHERE term = 36 AND target IS NOT NULL AND dti BETWEEN 0 AND 100;
```

The correlation with a binary target is a point-biserial correlation. It is small because default is hard to predict from one variable. Excluding the impossible DTI values (negative or above 100) is a data-quality decision that should be stated.

### Q13

```sql
WITH banded AS (
    SELECT year(issue_d) AS year,
           CASE WHEN fico_range_low < 680 THEN 'below 680'
                WHEN fico_range_low < 720 THEN '680 to 719'
                ELSE '720 and above' END AS band
    FROM loans
    WHERE fico_range_low IS NOT NULL
)
SELECT year, band,
       count(*) AS n_loans,
       round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY year), 1) AS share_of_year_pct
FROM banded
GROUP BY year, band
ORDER BY year, band;
```

A share within a group is a window sum with `PARTITION BY`. This is the calculation behind a PSI or a CSI: the distribution of a variable in each period.

### Q14

```sql
WITH acc AS (
    SELECT addr_state AS state, count(*) AS accepted
    FROM loans
    WHERE year(issue_d) = 2015
    GROUP BY 1
),
rej AS (
    SELECT state, count(*) AS rejected
    FROM 'data/processed/rejected.parquet'
    WHERE year(application_date) = 2015
    GROUP BY 1
)
SELECT state, accepted, rejected,
       round(100.0 * accepted / (accepted + rejected), 2) AS acceptance_rate_pct
FROM acc JOIN rej USING (state)
WHERE accepted + rejected >= 10000
ORDER BY acceptance_rate_pct;
```

Two aggregations in CTEs, then a join on the grouping key. Aggregating before joining avoids a row explosion. An inner join silently drops a state present on one side only, which should be checked.

### Q15

```sql
WITH acc AS (
    SELECT DISTINCT addr_state AS state, year(issue_d) AS year, loan_amnt AS amount
    FROM loans
)
SELECT year(r.application_date) AS year, count(*) AS rejected_applications_with_an_accepted_twin
FROM 'data/processed/rejected.parquet' r
WHERE EXISTS (
    SELECT 1 FROM acc a
    WHERE a.state = r.state AND a.year = year(r.application_date) AND a.amount = r.amount_requested
)
GROUP BY 1
ORDER BY 1;
```

`EXISTS` is a semi-join: it keeps a row of the left table if at least one match exists, without multiplying rows the way a plain join would when there are several matches. Almost every rejected application has such a twin, which shows that state, year and amount alone say nothing about why an application is accepted.

### Q16

```sql
WITH monthly AS (
    SELECT date_trunc('month', issue_d) AS month, avg(target) AS default_rate
    FROM mature
    WHERE term = 36 AND target IS NOT NULL
      AND issue_d BETWEEN DATE '2013-01-01' AND DATE '2015-12-31'
    GROUP BY 1
),
flagged AS (
    SELECT month, default_rate,
           default_rate > lag(default_rate, 1) OVER w AS up1,
           lag(default_rate, 1) OVER w > lag(default_rate, 2) OVER w AS up2,
           lag(default_rate, 2) OVER w > lag(default_rate, 3) OVER w AS up3
    FROM monthly
    WINDOW w AS (ORDER BY month)
)
SELECT month, round(100 * default_rate, 2) AS default_rate_pct
FROM flagged
WHERE up1 AND up2 AND up3
ORDER BY month;
```

Three rises in a row need the current month to be above the previous one, which was above the one before, which was above the one before that. `lag` with an offset looks further back, and a named window avoids repeating the clause. In another database the same idea works with a `LAG` in a subquery.

### Q17

```sql
WITH rates AS (
    SELECT year(issue_d) AS year, emp_length, count(*) AS n_loans, avg(target) AS default_rate
    FROM mature
    WHERE term = 36 AND target IS NOT NULL AND emp_length IS NOT NULL
    GROUP BY 1, 2
    HAVING count(*) >= 300
)
SELECT year, arg_max(emp_length, default_rate) AS riskiest_emp_length,
       round(100 * max(default_rate), 2)       AS default_rate_pct
FROM rates
GROUP BY year
ORDER BY year;
```

`arg_max(value, key)` returns the value at which the key is highest, a DuckDB shortcut for "top one per group". The usual way in any database is `row_number() OVER (PARTITION BY year ORDER BY default_rate DESC) = 1`. Employment length is stored as text, so no ordering of its values should be assumed.

### Q18

```sql
WITH monthly AS (
    SELECT date_trunc('month', issue_d) AS month, avg(target) AS default_rate
    FROM mature
    WHERE term = 36 AND target IS NOT NULL
      AND issue_d BETWEEN DATE '2013-01-01' AND DATE '2015-12-31'
    GROUP BY 1
)
SELECT month,
       round(100 * default_rate, 2) AS default_rate_pct,
       round(100 * avg(default_rate) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m_pct
FROM monthly
ORDER BY month;
```

A moving average is an aggregate window with an explicit frame, `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW`. The first two months average over fewer than three values. Averaging monthly rates gives equal weight to each month, regardless of its volume.
