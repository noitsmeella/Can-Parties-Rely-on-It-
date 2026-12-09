# Decisions

Every modelling choice is recorded here when it is made: date, choice, reason, alternatives considered, and any manual check performed. Entries are never deleted; a reversed decision gets a new entry that refers back to the old one.

Fields marked `[ ]` are to be filled in from `results/explore_report.txt`.

---

## D-00 · 2026-10 · Scope fixed before data work

**Choice**
- Investment (treaty-based) arbitration only.
- Primary task: binary outcome prediction for cases ending in an award.
- Settlement prediction is secondary and only if time allows.
- Time-based train/test split, not random.
- Majority-class baseline computed before any model.
- LLMs must state a confidence (0–100) with each prediction.

**Reasons**
- Commercial arbitration is confidential; investment arbitration has public records because a State is a party.
- A random split would place the same arbitrators and treaties in both train and test sets (leakage) and would not mimic real use, where only past cases are available.
- Without stated confidence, calibration cannot be measured.

**Alternatives considered**
- Five-category outcome prediction: rejected, categories too imbalanced.
- PITAD dataset: rejected, access terms unclear and rights reserved against AI training.
- ICSID panel database: rejected, lists designated candidates, not appointed arbitrators.

---

## D-01 · 2026-10-25 · Data source

**Choice** UNCTAD ISDS Navigator, **full data release as of 31/12/2023** (1,332 cases).

- File as downloaded: `UNCTAD-ISDS-Navigator-data-set-31December2023.xlsx`
- Download date: 2026-10-25, from UNCTAD's publication page (free, no registration)
- Saved as: `data/raw/isds_navigator.xlsx`
- Layout: data on sheet 1 with 11 note lines above the header (`HEADER_ROW = 11`); terms on sheet 2
- Terms of use: file links to UNCTAD's general terms; redistribution not stated → raw file **not tracked** in git
- Citation: *UNCTAD, Investment Dispute Settlement Navigator: full data release as of 31/12/2023 (excel format)*

**Reason** Latest free, complete public release; includes respondent, home State, sector, rules, institution, year, alleged and found breaches, amounts, outcome and arbitrators with roles.

**Alternatives considered** 31/07/2019 release (983 cases), used for a pilot run on 2026-10-25. Same layout; one column renamed (`BREACHES FOUND` → `IIA BREACHES FOUND`). Rejected: fewer cases, older test period.

---

## D-02 · 2026-10-25 · Outcome label

**Observed outcome values (n = 1,332)**

| Value | Count |
|---|---|
| Decided in favour of State | 361 |
| Pending | 354 |
| Decided in favour of investor | 268 |
| Settled | 177 |
| Discontinued for unknown reasons | 128 |
| Neither investor nor the State (liability found but no damages awarded) | 24 |
| Data not available | 20 |

State wins split by `IIA BREACHES FOUND`: jurisdiction declined 164 · all claims dismissed on the merits 188 · not available 9.

**Choice**

| Label | Definition | n | Investor share | Role |
|---|---|---|---|---|
| `label_a` | Award cases: 1 = decided in favour of investor; 0 = decided in favour of State (incl. jurisdiction declined) or neither | 653 | 41.0% | **primary** |
| `label_b` | As above, excluding `IIA BREACHES FOUND` = "None - jurisdiction declined" | 489 | 54.8% | robustness |

Settled, discontinued, pending and "data not available" are excluded from both; settled/discontinued kept separately.

**Reasons**
- A party weighing settlement cares whether the award will give it anything, at whatever stage it loses. `label_a` matches that question.
- "Neither" (liability found, no damages) gives the investor nothing → 0. Judgement call, noted in LIMITATIONS.
- `label_a` is larger.

**Alternatives considered** Merits-only as primary (`label_b`): smaller and less aligned with the settlement decision.

**Manual check** Investor wins: script 268 = outcome count 268. On the 2019 pilot the first run gave 205 instead of 191 because matching the word "investor" also caught "Neither investor nor the State"; fixed by matching "favour of investor". Excel filter check on the original file: `268`.

---

## D-03 · 2026-10-25 · Time split (provisional): train < 2014, test 2014–2018

Split on **year of initiation** (no year of conclusion in the data).

**Finding: strong right truncation.** Among award cases, investor share falls from 41.5% (initiated 2010–14) to 37.3% (2015–19) and 13.3% (2020–23). Pending share by cohort: 4% (2010–13), 13% (2014–16), 38% (2017–19), 81% (2020–23). Recent decided cases are the fast ones, and jurisdiction-declined awards rise to 34% (2017–19) and 67% (2020–23) of awards.

| Split | Train | Test A | Train pos | Test pos | Test B |
|---|---|---|---|---|---|
| < 2012 / ≥ 2012 | 306 | 347 | 45.4% | 37.2% | 256 |
| < 2014 / ≥ 2014 | 395 | 258 | 43.5% | 37.2% | 188 |
| **< 2014 / 2014–2018** | **395** | **225** | **43.5%** | **40.9%** | **169** |
| < 2015 / 2015–2019 | 434 | 204 | 43.8% | 37.3% | 151 |
| < 2016 / ≥ 2016 | 491 | 162 | 45.0% | 29.0% | 109 |

**Choice (provisional)** Train = initiated before 2014; test = initiated 2014–2018; award cases initiated 2019–2023 (33) excluded.

**Reasons**
- Meets train ≥ 200, test ≥ 80 for both labels with room for calibration bins.
- An open-ended recent test window would mostly measure truncation (test investor share 23–29%), not predictive reliability.
- Smallest train/test gap in base rate among candidates with a test set above 200.

**Alternatives considered** Test window ending 2017 (pending share 2017–19 is 38%); to check in Phase 1. Open-ended test windows: rejected for the reason above.

---

## D-04 · 2026-10-25 · Amount, claims and arbitrator fields

- **Amount claimed**: text (`3000.00 USD`, `11.00 EUR (12.50 USD)`); parse the USD figure. Missing 11.8% in award cases. Feature: log amount + missing flag.
- **Amount awarded**: **not used** — outcome information (leakage).
- **IIA breaches alleged**: `;`-separated; missing 11.5% in award cases. Features: count + flags for the most frequent types (chosen on the training set).
- **IIA breaches found**: outcome information — used only to define `label_b`, **never as a feature**.
- **Arbitrators**: one cell, `;`-separated, with roles. Missing 0.9% in award cases. Repeat-appointment feature: **keep (optional)**, counting only appointments in earlier-initiated cases.
- **Forum**: over a third of cases are not ICSID (UNCITRAL 411, SCC 56, ICC 26 …) → LLM prompts use the actual rules, not "an ICSID claim".

---
## D-05 · 2026-11-10 · Phase 1 features (reduced scope)

**Choice** Features: respondent (rare → "other", < 5 train cases), respondent region (continent, via country_converter), forum (ICSID / ICSID AF / UNCITRAL / SCC / other), sector (level 1), n_claims, top-6 alleged-claim flags (chosen on the train set), log amount claimed (USD) + missing flag.

**Result** train 395 (investor 43.5%, label_b 301) · test 225 (investor 40.9%, label_b 169). All respondents matched to a region.

**Deferred** Income group, OECD membership, development gap, arbitrator repeat appointment — time constraint; may be added if Phase 2 finishes early.

**Never used as features** Amount awarded, IIA breaches found, decisions, follow-on fields (outcome information).

**Observed shift** Test set has more European respondents (45% vs 32% in train; ECT renewable-energy cases 2014–18) and more missing alleged-claims data (17% vs 7%). Kept as is; checked in error analysis.

**Not committed** data/settled.csv (contains full raw columns; redistribution).

**Manual check** 5 random test rows (random_state=1) checked against the Excel file on 2026-11-10: year, label, n_claims, amount, forum all match ✔

---
## D-06 · 2026-11-10 · What counts as beating the baseline (set before any model is run)

**Choice** A model beats the baseline if the lower end of its bootstrap 95% interval for accuracy on the test set is above the majority-class accuracy, OR its Brier score's upper 95% bound is below the base-rate Brier.
**Reason** With 225 test cases, accuracy differences of 3–4 points can be chance. Brier is included because the study is about probabilities, not only right/wrong.
**Alternatives considered** Point estimate above baseline (too lenient for n = 225); significance test on paired predictions (more complex, same conclusion in most cases).
**Manual check** Majority acc 0.591 = 1 − 0.409 ✔ · base-rate Brier 0.2424 by hand ✔

---
## D-07 · 2026-11-16 · Models and cross-validation

**Choice** Logistic regression (C ∈ {0.1, 1, 10}) and gradient boosting (max_depth ∈ {2, 3}; lr 0.05, 200 trees, subsample 0.8). Preprocessing inside the pipeline: one-hot for categoricals, median imputation + missing indicators + scaling for numerics. Hyperparameters chosen by 4-fold time-series CV on the train set only, scored by Brier.
**Not used** Class weighting or resampling (SMOTE): they distort predicted probabilities, which is what this study measures. Random forest: dropped for time.
**CV result** prior-only 0.2459 · logreg 0.2473 (C=0.1) · gbm 0.2719 (depth 2) (results/cv_results.csv). Neither model beats the prior-only baseline in CV; both chose the simplest setting and gbm overfits. Structural features carry little signal. Recorded before the test set is opened; no further changes to features or models.

---
## D-08 · 2026-11-16 · Test-set result (evaluated once)

**Result** logreg: acc 0.609 [0.542, 0.671], Brier 0.2212 [0.2037, 0.2394], ECE 0.027 · gbm: acc 0.671 [0.609, 0.733], Brier 0.2098 [0.1907, 0.2306], ECE 0.041 · majority 0.591, base-rate Brier 0.2424.
**Judgement under D-06** Both models beat the baseline (Brier upper bound below 0.2424; gbm also on accuracy).
**Disagreement with CV** In CV neither model beat prior-only (D-07). Likely causes: small samples, and a 2014–18 cluster of similar cases (ECT renewable-energy claims). To be examined in error analysis; no model changes.
**Model used for comparison with LLMs** logreg, chosen by CV before the test set was opened. gbm reported alongside in Table 1.
**Manual check** logreg correct predictions counted: 137 / 225 = 0.609 ✔

---
## D-09 · 2026-11-24 · LLMs for Phase 3

**Choice** Two models, zero-shot only, one call per test case (225 × 2 = 450 calls).
- OpenAI `gpt-6.1-terra` via API. Temperature cannot be set (only the default, 1, is accepted); the API returns no dated version, so model name and run date are recorded per call.
- Meta `llama3.1:8b` run locally via Ollama 0.6.3 (Ollama ID 46e0c10c039e; 8.0B parameters; Q4_K_M quantization; context 131,072; released 2024-07-23), temperature 0.
**Reason** A commercial API model and an open-weights model anyone can run for free; two different developers, so findings are not about one vendor. Llama's fixed weights make its part fully reproducible.
**Stability check** Because GPT's temperature cannot be fixed, 20 random test cases are run a second time to measure agreement in predicted direction and the mean change in confidence.
**Deferred** Few-shot condition (time constraint).
**Limitations** The two models differ in size as well as developer, so differences cannot be attributed to either alone. Both models may have seen outcomes of 2014–18 cases in training (Llama released 2024-07); see LIMITATIONS.

---

## D-10 · 2026-11-24 · From LLM answers to probabilities

**Rule** The answer gives a predicted side and a confidence (0–100). P(investor wins) = confidence/100 if the prediction is "investor", and 1 − confidence/100 if it is "state". Example: "state, 80" → 0.20.
**Parsing** Case-insensitive search for `PREDICTION:` (investor|state) and `CONFIDENCE:` (an integer 0–100) anywhere in the answer. If either is missing or out of range, the case is recorded as a parse failure; if the model declines to predict, as a refusal. Both are excluded from calibration metrics and counted in results/llm_parse_summary.csv.
**Comparison set** Calibration is compared on cases where both models parsed, and the logistic model is evaluated on the same cases.
**Manual check** 3 random run-1 answers (random_state=7) checked by hand against their raw text: prediction, confidence and P(investor) all match ✔

---
## D-11 · 2026-12-09 · Phase 3–4 results

**Run** 450/450 answers parsed (225 per model), no refusals. GPT stability check: 20/20 same side, mean change in confidence 1.9 points.
**Comparison on the same 225 cases** (results/comparison.csv, results/reliability_bins.csv, figures/reliability_diagram.png)
- GPT-6.1 Terra: 171 correct (0.760 [0.702, 0.818]), Brier 0.1716, ECE 0.050, mean confidence 0.715 (−0.045 vs accuracy).
- Llama 3.1 8B: 138 correct (0.613), Brier 0.2428 (base rate 0.2424), ECE 0.070; 165 of 225 answers at P(investor) ≈ 0.40.
- Logistic regression: 137 (0.609), Brier 0.2212, ECE 0.027. Majority: 133 (0.591).
**Reading** Average confidence matching accuracy is not calibration: Llama's averages match, but its most confident "state" calls (n = 39) were right only half the time. GPT is 34 cases more accurate than the trained model on the same inputs; whether this reflects reasoning or memorised outcomes is not identified (see LIMITATIONS).
**Manual check** GPT accuracy 171/225 = 0.760 ✔ · GPT ECE recomputed by hand from the five bins = 0.050 ✔

---

<!-- Template for new entries

## D-XX · YYYY-MM-DD · Title

**Choice**
**Reason**
**Alternatives considered**
**Manual check**

-->
