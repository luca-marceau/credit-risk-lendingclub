# Credit Risk Modeling — Lending Club

> *If I were Lending Club, which loans would I accept, and at what rate?*

A student project on the public Lending Club data (2007-2018). It follows one question from the raw files to a lending policy and a monitoring plan: how risky is each loan, what does a default cost, which loans are worth making, how would the change be tested, and how would the model be watched afterwards. Pricing is one part of it, the core is the risk model and the accept/reject decision.

Everything is reproducible from the raw files with a few commands (see [Reproduce](#reproduce)), and every number below comes from an executed notebook.

## TL;DR

1. **The default rate depends a lot on the loan.** For 36-month loans of 2013-2015 it goes from 5.3 % (grade A) to 41.5 % (grade G). But it also rose from 10.6 % for 2011 loans to 14.9 % for 2015 loans while volume grew twenty-fold (notebook 01).
2. **Honest signal is modest.** The best single application variable, the FICO score, has an AUC of 0.596. Most columns of the dataset describe what happens after the loan and give an AUC of 0.91 or even 1.00, which is leakage; 38 such columns are excluded and a test checks it (notebook 00).
3. **Gradient boosting beats Lending Club's own sub-grade, but not by much.** On 162,234 loans issued in July-December 2015, which no model had seen, AUC is 0.703 for LightGBM (95 % interval 0.700-0.707), 0.681 for the sub-grade and 0.677 for my scorecard. The scorecard is slightly *worse* than the sub-grade, and I report it as it is (notebooks 04-06).
4. **The raw probabilities are too low** (13.4 % predicted for 14.7 % observed) because 2013-2014 was calmer than late 2015. Recalibrating on the most recent labeled loans brings it to 14.6 % (notebook 06).
5. **A model-based cutoff would have earned more.** With assumed costs, refusing the riskiest 17 % of the test loans raises the net profit from 17.5 to 32.6 million dollars and beats the same policy built on the sub-grade (23.9 million at the same volume). That is a result on past loans, to be confirmed by an experiment (notebooks 08-10).
6. **The model drifted without the usual alarm.** The PSI of the score stayed below 0.03 over the whole period, but loans issued in 2016-2017 defaulted early 1.2 to 1.4 times more than the model expected (notebook 11).

| Where the model beats the benchmark | Calibration and lift on the test loans |
|---|---|
| ![strategy and profit curves](reports/figures/09_strategy_and_profit_curves.png) | ![calibration and lift](reports/figures/06_calibration_and_lift.png) |

| Expected loss against realized loss | Observed early default over expected |
|---|---|
| ![expected vs realized loss](reports/figures/08_expected_vs_realized_loss.png) | ![early default drift](reports/figures/11_early_default_drift.png) |

## Data

[Lending Club loan data](https://www.kaggle.com/datasets/wordsforthewise/lending-club) (Kaggle, `wordsforthewise/lending-club`), license **CC0: Public Domain**. The raw files are not redistributed: download them and put them in `data/raw/`.

- `accepted_2007_to_2018Q4.csv.gz`: 2,260,668 loans and 151 columns (required).
- `rejected_2007_to_2018Q4.csv.gz`: 27,648,741 rejected applications with 9 columns (used for the selection-bias discussion and the acceptance rates).

Scope: US consumer loans, 2007-2018. The model is built on **accepted** loans only.

## What I did

| Notebook | Question | What came out |
|---|---|---|
| [00 Audit and target](notebooks/00_audit_target.ipynb) | What is a default, and which loans can be judged? | Target: charged off = 1, fully paid = 0, everything else unknown. A loan is kept only if its term ended before 31 Dec 2018: 676,459 mature loans. 38 post-origination columns excluded. |
| [01 Portfolio analysis](notebooks/01_portfolio_analysis.ipynb) | How is risk distributed? | Default rate by grade, purpose, state, vintage; FICO, DTI and income are monotone with default. |
| [02 Feature engineering](notebooks/02_feature_engineering.ipynb) | What can be built from the application? | 55 features; ratios and indicators checked against raw data; preprocessing fitted on training only. |
| [03 Temporal split](notebooks/03_temporal_split.ipynb) | How do we evaluate honestly? | Train 2013-2014, validation H1 2015, test H2 2015. A random split hides a 1.3-point under-prediction. |
| [04 Baseline and scorecard](notebooks/04_baseline_and_scorecard.ipynb) | What does the sub-grade achieve, and a simple scorecard? | WoE/IV, 15 variables, PDO scaling (20 points double the odds). Scorecard AUC 0.677, sub-grade 0.681. |
| [05 Gradient boosting](notebooks/05_gradient_boosting.ipynb) | Is there more signal? | LightGBM with monotone constraints, 25-draw search; SMOTE and reweighting do not help. |
| [06 Evaluation](notebooks/06_evaluation.ipynb) | Is it better, and can the probabilities be trusted? | AUC 0.703 against 0.681 (DeLong z = 14.6); Platt recalibration. |
| [07 Explainability](notebooks/07_explainability.ipynb) | Why this score? | SHAP, reason codes for declined applicants from SHAP and from the scorecard. |
| [08 Expected loss and pricing](notebooks/08_expected_loss_and_pricing.ipynb) | What does a default cost and what rate covers it? | LGD 0.886, EAD 57 % of the amount; expected loss 7.0 % against 7.5 % realized; underpriced riskiest decile. |
| [09 Lending policy](notebooks/09_lending_policy.ipynb) | Which loans do we accept? | Cutoff chosen on validation, applied to test; swap-set analysis; what the rejected file says. |
| [10 A/B test design](notebooks/10_ab_test_design.ipynb) | How do we prove it? | Design, sample size, early indicator, simulation (flagged as such). |
| [11 Monitoring and fairness](notebooks/11_monitoring_and_fairness.ipynb) | Does it keep working, and for whom? | PSI/CSI, early-default drift, state-level acceptance and calibration. |

The project also has a [model card](docs/model_card.md), [interview notes](docs/interview_notes.md) for each part, [18 SQL drills](docs/sql_interview_drills.md) with [solutions](docs/sql_interview_solutions.md) (each solution is run by a test), and a [data dictionary](docs/data_dictionary.md).

## Main results

All on the 162,234 loans of 36 months issued from July to December 2015, mature at the extraction date.

| Model | AUC | Gini | KS | Brier | Mean predicted | Observed |
|---|---|---|---|---|---|---|
| Sub-grade (benchmark) | 0.6814 | 0.363 | 0.267 | 0.1198 | 12.40 % | 14.71 % |
| Scorecard (WoE, 15 variables) | 0.6766 | 0.353 | 0.255 | 0.1195 | 13.12 % | 14.71 % |
| LightGBM | 0.7034 | 0.407 | 0.294 | 0.1171 | 13.38 % | 14.71 % |
| LightGBM, Platt recalibrated | 0.7034 | 0.407 | 0.294 | 0.1169 | 14.56 % | 14.71 % |

The policy results (notebook 09), under costs that are my own assumptions (funding 3 %, operating cost 1 %, per year):

| Policy | Accepted | Default rate | Net profit |
|---|---|---|---|
| Accept all | 100 % | 14.71 % | 17.45 M$ |
| Sub-grade cutoff (chosen on validation) | 93.6 % | 13.48 % | 22.70 M$ |
| LightGBM cutoff (chosen on validation) | 83.4 % | 11.59 % | 32.55 M$ |

## What I would recommend

- Decline the loans with a raw model probability above about 21 %, roughly 17 % of the applications of the period, after an experiment as designed in notebook 10. The profit curve is flat between 70 % and 85 % acceptance, so the exact cutoff matters less than the principle.
- Look at the lower grades first: in the second half of 2015, loans of grades E, F and G earned a gross profit of 0.76, -3.16 and -14.85 per 100 funded, and the riskiest decile of the model is charged almost 4 points less than its risk requires.
- Monitor early default against expectation, and recalibrate regularly, rather than relying on the PSI alone.

## Honest limitations

- **Selection bias.** Only accepted loans have outcomes. Lending Club accepted no loan below a FICO of 660 in 2012 (the year I checked), and the 2013-2015 data start at 662, so the model says nothing about those borrowers, and I can evaluate a tighter policy but not a looser one. I did not try to infer outcomes for rejected applicants.
- **The effect is modest.** An AUC of 0.70 is a better ordering of risk, not a way to know who will default. The scorecard does not beat Lending Club's sub-grade.
- **The profit figures depend on my assumptions** (funding cost, operating cost, margin, the profit of a rejected loan set at zero). The sensitivity table in notebook 08 shows that one point of cost moves the average conclusion by one point of rate. Lending Club earned fees and investors bore the losses, so the question "if I were Lending Club" treats the loans as if they were on its balance sheet.
- **One test period** of six months in 2015, one economic cycle. Nothing here says how the model behaves in a downturn. The split is by issue date and not by what was known at the time (the outcomes of 2014 loans were not known in July 2015).
- **The model drifted after 2015.** It was not refitted on later data, and this is not tested.
- **Fairness.** The dataset has no protected attribute. I looked at state-level acceptance and calibration, which can raise flags but cannot show or exclude discrimination. The reason-code texts have not been reviewed by anyone in compliance, and I am not a lawyer.
- **Correlation is not causation.** The tables by grade, purpose, state or verification status describe associations (for example, verified incomes default more, most likely because Lending Club verifies the riskier applications).
- **The simulation in notebook 10 is not an experiment.** It uses real outcomes with an assumed assignment, and the effect it assumes is the retrospective one.

## Reproduce

Prerequisites: [`uv`](https://docs.astral.sh/uv/) and, on macOS, `brew install libomp` (needed by LightGBM). Python 3.12 is pinned by the project.

```
make setup       # create .venv, install dependencies
make data        # CSV.gz -> Parquet in data/processed/ (a few minutes)
make features    # feature table and reference table
make notebooks   # run the 12 notebooks in order, saving their outputs (about 15 minutes)
make test        # pytest
make all         # everything above, in order
```

Seeds are fixed (`SEED = 42`). The notebooks write predictions and models to `data/processed/`, which is not tracked by git, so they must be run in order.

## Repository

```
data/raw/           the two Kaggle files (not tracked)
data/processed/     Parquet files, predictions, models (not tracked)
notebooks/          00 to 11, one business question each, SQL written inside the notebooks
src/credit_risk/    ingestion, leakage classification, features, splits, scorecard, evaluation
tests/              unique keys, impossible values, leakage, temporal split, scorecard, metrics, SQL solutions
docs/               model card, interview notes, SQL drills and solutions, data dictionary
reports/figures/    the figures used in the notebooks and this README
```

## Skills shown

SQL (DuckDB: window functions, CTEs, conditional aggregation) on a 2.3-million-row table; leakage and censoring handling; temporal validation; credit scorecards (WoE, IV, PDO); gradient boosting with monotone constraints; calibration; DeLong test and bootstrap intervals; SHAP and reason codes; expected loss; policy and swap-set analysis; experiment design and power; PSI/CSI and drift; tests and reproducibility.
