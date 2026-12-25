# CV line and LinkedIn text

Written so that every claim matches the notebooks. Nothing says "production" or "deployed", because the project never was.

## CV (one project entry)

**Credit risk modeling on Lending Club data** (Python, SQL/DuckDB, LightGBM, SHAP) — personal project, GitHub link

- Built an end-to-end default model on 2.26 M loans: target and censoring rules, leakage audit of 151 columns (38 post-origination columns excluded and tested), temporal train/validation/test split.
- On 162,234 held-out loans from H2 2015, LightGBM with monotone constraints reached an AUC of 0.703 against 0.681 for Lending Club's own sub-grade (DeLong test, p < 0.001); a WoE scorecard reached 0.677. Recalibrated the probabilities on recent loans (mean prediction 13.4 % → 14.6 % for 14.7 % observed).
- Turned the model into an accept/reject policy chosen on a validation period: under stated cost assumptions, the net profit on the test loans rose from 17.5 to 32.6 M$ and exceeded the sub-grade policy by 8.6 M$ at equal volume. Wrote the A/B test design to confirm it (sample size, early indicator, simulation).
- Showed that the model drifted after 2015 (early defaults 1.2-1.4× the expectation for 2016-2017 loans) while the score PSI stayed below 0.03.

Shorter version (one line): *Credit risk project on Lending Club data: leakage-safe default model (LightGBM, AUC 0.703 vs 0.681 for the lender's grade on 2015 out-of-time loans), calibration, expected loss, accept/reject policy and drift monitoring.*

## LinkedIn post

I built a credit risk project on the public Lending Club data to answer one question: *if I were the lender, which loans would I accept?*

What I did: defined the default target and handled loans whose outcome is not known yet, found 38 columns that describe what happens after the loan (one of them alone gives an AUC of 1.00), split the data by time, and compared Lending Club's own grade, a WoE scorecard and a LightGBM model on loans none of them had seen.

What I found, including the parts that did not go well:
- LightGBM ranks late-2015 loans better than the lender's grade (AUC 0.703 against 0.681), but the improvement is modest, and my scorecard was slightly worse than the grade.
- The model's probabilities were too low because 2013-2014 was a calmer period. Recalibrating on recent loans fixed most of it.
- With cost assumptions that I state and that drive the result, a model-based cutoff would have raised the net profit on the test loans by about 87 %. I treat that as a hypothesis for an experiment, and I wrote the design of the A/B test.
- After 2015 the model drifted: early defaults ran 20 to 40 % above its expectation, while the usual stability indicator (PSI) showed nothing.

Limits: only accepted loans have outcomes, one six-month test period, no protected attributes in the data so fairness can only be explored by state.

Code, notebooks (SQL written inside them), model card and tests: [GitHub link]
