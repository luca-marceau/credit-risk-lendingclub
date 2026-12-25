# Model card: Lending Club default model

A model card describes what a model is for, how it was built, how well it works, and where it should not be used. This one covers the LightGBM model of notebooks 05-06. It is a student project built on public data and has never been used for real lending decisions.

## Model details

- **Task.** Predict the probability that a 36-month consumer loan is charged off, using only information available on the application date.
- **Algorithm.** LightGBM gradient boosting, 1,362 trees, learning rate 0.02, 31 leaves per tree, minimum 100 loans per leaf, 40 % of the variables sampled per tree, L2 penalty 50, early stopping on the validation AUC. Seed 42.
- **Monotone constraints** on five variables: FICO score and annual income (risk can only fall as they rise), DTI, payment-to-income and loan-to-income (risk can only rise).
- **Inputs.** 55 application-time variables (51 numeric, 4 categorical). State and zip code are not used. Lending Club's own grade, sub-grade and interest rate are not used either; they serve as a benchmark.
- **Calibration.** A Platt scaling (logistic regression on the logit of the raw probability) fitted on the validation loans. The calibrator is applied in the notebooks and is not stored with the model file.
- **Companion model.** A scorecard (WoE bins, logistic regression on 15 variables, 20 points to double the odds, 600 points at 30:1) for explanation and as a baseline.

## Intended use

Ranking 36-month loans by default risk and, with the recalibration and cost assumptions documented in notebooks 08-09, evaluating accept/reject cutoffs on past data.

## Out of scope

- Use on 60-month loans (the model was fitted on 36-month loans only).
- Use on applicants below a FICO score of about 660, who are almost absent from the data.
- Any real lending decision. The model has not been validated by a risk or compliance team, and it has not been refitted on data after 2015.
- Estimating the cause of a default.

## Data

- Lending Club accepted loans, 2007-2018, from Kaggle (CC0).
- Sample: 36-month loans that had reached the end of their term by 31 December 2018 (issued up to December 2015), with a known outcome. Charged off = 1, fully paid = 0.
- Training: 262,992 loans issued in 2013-2014 (13.19 % default). Validation: 120,790 loans, January-June 2015 (15.12 %). Test: 162,234 loans, July-December 2015 (14.71 %).
- Preprocessing fitted on the training set: clipping of amounts and ratios at the 0.5th and 99.5th percentiles, grouping of categories below 1 % into `rare`. Missing values are left to the model.

## Performance (test set, July-December 2015)

| | Sub-grade | Scorecard | LightGBM |
|---|---|---|---|
| AUC (95 % interval) | 0.6814 (0.6781-0.6854) | 0.6766 (0.6729-0.6804) | 0.7034 (0.7002-0.7068) |
| Gini | 0.363 | 0.353 | 0.407 |
| KS | 0.267 | 0.255 | 0.294 |
| Brier | 0.1198 | 0.1195 | 0.1171 |

- LightGBM against the sub-grade: +0.022 AUC (DeLong z = 14.6); against the scorecard: +0.027 (z = 25.6).
- Monthly AUC of LightGBM between 0.6994 and 0.7094 in each of the six test months.
- Calibration: raw predictions average 13.38 % for 14.71 % observed; after Platt scaling 14.56 %, and the largest gap between a decile's prediction and its observed rate is 1.03 points (2.55 before).
- Riskiest decile: 33.8 % default (lift 2.30); safest decile 2.7 % (lift 0.18); the riskiest 30 % of loans contain 53.7 % of the defaults.

## Explanation

SHAP and the scorecard points both give a main role to the FICO score, recent credit activity, the DTI and the payment-to-income ratio. On 300 high-risk loans the two methods share on average 2.56 of their four main reasons. The reason texts in notebook 07 are examples and have not been reviewed for regulatory use.

## Known weaknesses

- **Level of risk.** The model under-predicts defaults of loans issued after its training period (1.3 points on the test set). Recalibration on recent data is needed.
- **Drift.** For loans issued in 2016-2017, early defaults were 1.2 to 1.4 times the model's expectation, although the PSI of the score stayed under 0.03.
- **Segments.** The model's probabilities are compressed compared with what the Lending Club grades show: too high for grade A (7.03 % predicted, 5.15 % observed in the second half of 2015) and too low for grade G (37.98 % predicted, 53.33 % observed, on only 150 loans).
- **Geography.** The calibration by state differs from observed rates by more than four points in some states (South Carolina, Oregon), although state is not an input. The cause was not identified.
- **Selection bias.** Trained and evaluated only on loans that Lending Club accepted.

## Fairness

The dataset contains no protected attribute, so no disparate impact measure by race, sex or age can be computed. The state and the zip code are excluded from the model because of their proximity with protected characteristics. Acceptance by state varies from 8.23 % to 16.81 % in the data, and the model's refusal rate by state from 13.00 % to 19.41 %; this does not by itself show discrimination. Removing `home_ownership` and `purpose` costs 0.0015 of validation AUC and could be proposed to a compliance team as a less discriminatory alternative.

## Monitoring (proposal)

PSI of the score and CSI of the main inputs monthly (alert above 0.10); observed early default (12 months) against 0.336 times the mean predicted probability, quarterly; AUC and calibration on mature loans, with a three-year delay; acceptance and refusal rates by state. Thresholds other than the PSI ones are my proposals.

## How to reproduce

`make all` from the raw files (see the README). The model is saved in `data/processed/models/lightgbm.joblib`, which is not tracked by git.
