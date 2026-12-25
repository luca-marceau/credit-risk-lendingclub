# Interview notes

Possible interview questions for each part of the project, with a short answer.

## Part 0 - Setup and data ingestion

**Why convert the CSV to Parquet?**
Parquet stores data by column, compressed and typed. A query reads only the columns it needs instead of re-parsing a multi-gigabyte text file each time. The conversion is done once (`make data`).

**How do you make the project reproducible?**
A pinned Python version and dependencies (`pyproject.toml` and `uv.lock`), fixed seeds, raw data kept outside git, and one command that rebuilds everything from `data/raw/`. Anyone cloning the repository gets the same environment.

**Why not let the CSV reader guess column types?**
A guess from a sample can be wrong and fail silently. Here types are inferred from the whole file, identifiers are forced to text (an `id` is not a quantity), and dates such as `Dec-2015` are parsed explicitly.

## Part 1 - Audit and target definition

**How did you define a default?**
`Charged Off` is 1 and `Fully Paid` is 0, including their `Does not meet the credit policy` variants, which carry a final outcome. Loans still current, late or in grace period have no known outcome and get `NULL`, so they are excluded from every average. Among labeled loans, 19.98 % are defaults.

**Why not label unfinished loans as good?**
It would hide losses that have not happened yet and understate the default rate, most of all for recent loans.

**What is censoring and how did you handle it?**
Loans issued recently have not had time to default, so their outcome is unknown, and the few known ones are probably skewed towards early defaults. A loan is kept only if its issue date plus its term falls before the extraction date (31 December 2018). That keeps 621,169 loans of 36 months and 55,290 of 60 months, all with a known outcome.

**What is data leakage? Give examples from this dataset.**
Using information not available at decision time. Here, `total_pymnt`, `recoveries`, `last_pymnt_d`, `last_fico_range_high`, `out_prncp` and the hardship and settlement columns all exist only after the loan has run. A single leaking column reaches an AUC of 1.000, against about 0.59 for the application FICO score. 38 columns are flagged and a test fails if one reaches the features.

**How do you treat missing values?**
First find out why they are missing. `mths_since_last_delinq` is most likely empty when the borrower never had a delinquency, so it becomes an indicator plus a value. `mort_acc` is empty for every loan issued before 2012, so its gap looks like a date effect. Imputation values such as medians are computed on the training set only.

**SQL: how do you get each group's share of the total in one query?**
`SUM(count(*)) OVER ()` after a `GROUP BY`. The window function runs after the aggregation and adds up the group counts, without a second query or a self-join.

## Part 2 - Feature engineering

**Which variables did you build and why?**
Ratios that say how heavy a loan is for the borrower: `payment_to_income` (monthly instalment over monthly income), `loan_to_income` and `revol_bal_to_income`. Plus a mean FICO score, the length of the credit history at application, the employment length as a number, and indicators for events that never happened (an empty `mths_since_last_delinq` usually means no delinquency). Each is checked against the raw data in a second SQL query.

**How do you avoid leakage when you build a feature?**
Only columns known on the application date can enter. The list is explicit in `leakage.py`, a guard compares every column used by the feature query with that list, and a test fails if a post-origination column appears. A date-based feature must be computed at the issue date and not at the extraction date.

**Why did you leave the state and the zip code out of the model?**
Geography can act as a proxy for protected characteristics such as race. The variables are legal to collect but using them may have a discriminatory effect. They are analysed separately, in the fairness part, instead of being fed to the model.

**Which preprocessing steps must be fitted on the training set only?**
Everything that learns something from the data: clipping bounds (winsorizing at the 0.5th and 99.5th percentiles), imputation values, the grouping of rare categories, bin edges. Fitting them on all the data would let information from the test period leak into training.

## Part 3 - Temporal validation

**Why not split randomly?**
A model is used on future loans. A random split puts loans from the same months in the train and test sets, and the test no longer resembles deployment. In this project the random split did not inflate the AUC (0.694 random against 0.701 out of time), but it hid a 1.3-point under-prediction of the default rate (predicted 13.39 %, observed 14.71 %), which only the temporal split shows.

**What is the weakness of your temporal split?**
It is out of time on the issue date, not on what was known. In July 2015 the outcome of a loan issued in 2014 was not known yet. A strict version that only trains on loans issued before July 2012 gives an AUC of 0.647, but it uses 33,694 loans and mixes size and age effects, so I use it as a warning and not as the reference.

**How did you choose the three periods?**
Training 2013-2014, validation January to June 2015 and test July to December 2015. The test ends in December 2015, the last month in which 36-month loans reached their term before the extraction date. Validation tunes and calibrates and the test is used once.

**How would you test that there is no overlap?**
Two assertions in a test: the last training date is before the first validation date, and the loan ids of the three sets are disjoint.

## Part 4 - Baseline and scorecard

**What are the weight of evidence and the information value?**
For a bin, WoE = ln(share of repaid loans in the bin / share of defaulted loans in the bin): positive for safe bins, negative for risky ones. IV sums (share of repaid - share of defaulted) × WoE over the bins of a variable and measures its separating power: under 0.02 useless, 0.02 to 0.1 weak, 0.1 to 0.3 medium. The best variable here is FICO with an IV of 0.135.

**Why a scorecard when gradient boosting is more accurate?**
The scorecard is transparent: each bin has points and the score is their sum, so a decision can be explained to an applicant and audited. It also gives a baseline. Here it comes within 0.005 AUC of Lending Club's own sub-grade (0.677 against 0.681 on the test set), and gradient boosting adds 0.027 over it.

**How are the points computed?**
The logistic regression gives log-odds of default. Points = Offset - Factor × log-odds, with Factor = PDO / ln 2 and Offset = base score - Factor × ln(base odds). With a PDO of 20, 20 points double the odds of being a good loan; the base is 600 points at good:bad odds of 30:1. A test checks that the sum of the points reproduces the model.

**What does a negative coefficient in a WoE regression mean, and what if one is positive?**
WoE is positive for safe bins, so each coefficient should be negative. A positive coefficient means that the variable fights the others (usually because of collinearity) and is removed or the selection is reviewed. All 15 coefficients here are negative.

**Why do you filter correlated variables before the regression?**
Two variables carrying the same information make the coefficients unstable and hard to read. Walking down the IV ranking, a variable is dropped if its WoE correlates above 0.7 with a stronger one that was already kept (10 of 25 were dropped).

## Part 5 - Gradient boosting

**What does a monotone constraint do and why use it?**
It forces the prediction to move in one direction when a variable increases, all else equal: here higher FICO or income can only lower risk, higher DTI, payment-to-income or loan-to-income can only raise it. It reduces overfitting and prevents behaviours that a regulator or applicant would find absurd. The cost was about 0.001 of validation AUC.

**Why did you not use SMOTE?**
With 14 % of defaults and 263,000 training loans the imbalance is moderate. SMOTE creates synthetic borrowers by interpolating, which can produce profiles that do not exist and distorts the probabilities that pricing needs. I compared reweighting (AUC fell to 0.641) and undersampling (predicted rate 47.5 % for a true 15.1 %): neither helped, so the data stay as they are.

**How did you tune, and how much did it matter?**
A random search of 25 configurations with early stopping on the validation AUC. The AUCs ranged from 0.6913 to 0.6949, and the top eight differ by 0.0007. The default settings would have been almost as good. Tuning matters less than the choice of data and validation.

**Why is the validation AUC of the winner optimistic?**
The same set is used for early stopping and for choosing the configuration, so the winner is chosen partly because of luck on that set. The test set is the unbiased measure.

## Part 6 - Evaluation

**How do you compare two models with a significance test?**
Both AUCs are computed on the same loans, so they are correlated and comparing two confidence intervals is not enough. DeLong's test estimates the covariance between the two AUCs and tests whether their difference is zero. LightGBM against the scorecard: +0.0268, z = 25.6.

**AUC against calibration: why do both matter?**
The AUC says whether risky loans are ranked above safe ones, which is what an accept/reject decision needs. Calibration says whether a predicted 20 % means about 20 %, which is what pricing and provisions need. A model can rank perfectly and be wrong by a constant. Here LightGBM has an AUC of 0.703 but predicts 13.4 % on average for 14.7 % observed.

**How did you recalibrate?**
Platt scaling (a logistic regression on the logit of the prediction) fitted on the validation set and applied to the test set. The mean prediction goes from 13.38 % to 14.56 % for 14.71 % observed and the largest gap by decile falls from 2.55 to 1.03 points. Isotonic regression gave almost the same result with more freedom, so I kept the simpler method.

**How do you read a lift table?**
Loans are sorted by predicted risk and cut in deciles. Lift is the decile's default rate over the average. The riskiest decile has a default rate of 33.8 % (lift 2.30), the safest 2.7 % (lift 0.18), and the riskiest 30 % of loans contain 53.7 % of the defaults.

**Is a 0.02 AUC improvement worth anything?**
Statistically yes (large sample), and in money it depends on the decision. In notebook 09 the model policy earned 8.6 million dollars more than the sub-grade policy at the same acceptance rate, on 1,755 million funded, under assumed costs.

## Part 7 - Explainability

**What does a SHAP value mean?**
The contribution of a variable to a prediction for one loan, compared with an average loan; the contributions add up to the difference between this prediction and the average one (checked: the gap is 0.0). Positive means that the variable pushes the risk up. It describes how the model uses a variable, not a cause of default.

**What is an adverse action notice and what does ECOA/Regulation B ask for?**
When a lender refuses credit it must tell the applicant the principal reasons. A lender needs a defensible way to turn the model into a short list of reasons in plain language. I am not a lawyer, and the texts in the notebook have not been reviewed by compliance.

**Scorecard reasons against SHAP reasons?**
In the scorecard, the reasons are the variables where the applicant has the fewest points compared with the average applicant: simple and stable. SHAP explains the more accurate model, but it spreads the credit among correlated variables and can list the same thing twice (accounts opened in the last 12 and 24 months). The two methods share on average 2.56 of their 4 reasons, and agree on the first one for 60 % of the high-risk loans.

**How do you check that a model behaves sensibly?**
Dependence plots, and the correlation between each variable and its SHAP value: for the five constrained variables it is between 0.97 and 0.99 in absolute value, with the expected sign.

## Part 8 - Expected loss and pricing

**What are PD, LGD and EAD?**
Probability of default, loss given default (the share of the exposure never recovered) and exposure at default (what is still owed when the default happens). Expected loss = PD × EAD × LGD. For this data, EAD is on average 57 % of the amount funded and LGD 0.886, so recoveries are small.

**Why is the LGD almost the same in each grade?**
Unsecured consumer loans: there is no collateral whose value would depend on the borrower, and recoveries are on average 934 dollars per defaulted loan whatever the grade. What changes with the grade is the EAD (49.5 % for A to 68.7 % for G), since riskier borrowers default earlier.

**How do you compute the rate needed to cover the risk?**
Required rate = funding cost + operating cost + margin + EL / (3 × F), where F = 0.4437 is the interest actually received as a share of rate × 3 years (loans amortize and are repaid early). The first three terms are explicit assumptions, and the sensitivity table shows that they move the conclusion on the average, one point of cost for one point of rate.

**What did you find?**
The gross profit per 100 funded was between 7 and 10 in every grade in 2013-2014, but in the second half of 2015 it fell to 0.76 (E), -3.16 (F) and -14.85 (G) because defaults rose faster than rates. The expected loss of the model is 7 % below the realized one (145.5 against 156.1 million dollars) and the model's probabilities are compressed compared with what the grades show at the extremes.

## Part 9 - Lending policy

**How do you turn a model into a policy?**
A cutoff on the predicted risk. It is chosen on the validation set (maximum net profit, 82 % of loans accepted, raw probability 0.2148) and applied unchanged to the test set (83.4 % accepted, default rate 11.59 %, net profit 32.55 million dollars against 17.45 million without a policy).

**What is a swap set?**
The loans that a new policy accepts and the old one refuses (swap-in), and the reverse (swap-out), at the same total acceptance. The new policy is better if its swap-ins are better than its swap-outs. Here swap-ins default at 21.13 % and still earn +1.78 per 100, swap-outs default at 26.49 % and lose 3.69 per 100.

**What is reject inference and why does it matter here?**
Outcomes are only observed for accepted loans, so the performance of a policy on rejected applicants has to be guessed. In this data Lending Club accepted nothing below a FICO of about 660 in 2012, so the model knows nothing about those borrowers. We can evaluate a tightening of the policy, not a loosening. I did not try to infer outcomes, because the assumptions cannot be tested.

**Why didn't the profit-based rule win?**
It accepts a loan if its rate covers the expected loss and the costs. At the same acceptance share it earned less (29.3 against 33.8 million) than the plain PD cutoff. My reading: it relies on grade-based LGD and EAD and on a PD that is compressed at the extremes, and it trusts the rate charged.

## Part 10 - Experiment design

**How would you test the new rule in production?**
A champion/challenger experiment: applicants are randomized once to the current rule or to the model rule. The primary metric is net profit per application, with rejected applications counting as zero. Guardrails are funded volume, default rate of funded loans and acceptance by state and income band. The outcome takes 36 months, so the decision rests on an early indicator (default within 12 months), confirmed later.

**How did you size it?**
n per arm = 2 (z_α/2 + z_β)² σ² / δ², with σ = 3,349 dollars of net profit per loan and δ the effect to detect. For the full retrospective effect (93.1 dollars per application) it is 20,333 per arm, about 1.5 months of volume. For half of the effect it is 81,330 (6 months) and for a quarter 325,317 (24 months): the sample size varies with the inverse square of the effect.

**What is a triggered analysis?**
Looking only at the applications on which the two rules differ. Applications that both rules accept or refuse bring noise and no signal. Here it divides the size needed by about three (6,854 applications per arm instead of 20,333).

**How good is a 12-month default as an early indicator?**
Across 171 cells of sub-grade and quarter, its correlation with the final default rate is 0.974 (0.942 at 6 months), and 33.6 % of the final defaults appear within the first year. But the cells differ mostly by risk grade, so this proves less than it seems about its ability to predict the difference between two arms.

**Why is your simulation not a proof?**
It resamples real loans, assigns them randomly to two arms and replaces the outcomes of the refused loans by zero. It checks the design (5.0 to 5.6 % false alarms in an A/A test, 87.8 % detection at 20,000 per arm), but the effect it uses is the retrospective one, which is exactly what a real experiment has to verify.

## Part 11 - Monitoring and fairness

**What are PSI and CSI?**
The PSI compares the distribution of the score in a new period with a reference period: the sum over ten bins of (share_new - share_ref) × ln(share_new / share_ref). Below 0.10 stable, above 0.25 a large shift. The CSI is the same on an input variable.

**Can a model drift without the PSI moving?**
Yes, and it happened here. The PSI of the score stayed below 0.03 up to 2018, but the observed early default rate was 1.2 to 1.4 times the expected one for loans issued in 2016 and 2017. The PSI tracks the inputs and outputs distribution, not whether the relation between the inputs and the outcome still holds. An outcome-based indicator is needed too.

**How do you monitor a model whose outcome takes three years?**
With an early indicator of the outcome (here 12-month default, compared with 0.336 times the mean predicted probability), and by recalibrating on the latest labeled loans. The full AUC on mature loans arrives with a three-year delay.

**What can and can't you say about fairness with this data?**
There is no protected attribute. Acceptance by state varies by a factor of two (8.23 % in Mississippi to 16.81 % in Minnesota) and the model's refusal rate by 1.5, but states differ in their applicants. Calibration is off by more than four points in a few states (South Carolina, Oregon), which is outside the sampling noise. This is where a fair-lending review would start, and it proves nothing about discrimination by itself.

**What is a less discriminatory alternative?**
A model that serves the same business purpose with less disparity for a protected group. Removing `home_ownership` and `purpose` costs 0.0015 of validation AUC. It shows that the removal is cheap, but without protected-group data I cannot show that it reduces any disparity.
