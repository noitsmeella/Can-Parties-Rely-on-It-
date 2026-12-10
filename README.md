# Can Parties Rely on It?

**AI outcome predictions and the duty to verify in investment arbitration**

> Status: **complete** (December 2026). Data, code, prompts, raw model answers and every modelling decision are in this repository.

## Research question

AI tools are increasingly presented as able to predict the outcome of arbitral proceedings, and parties may decide whether to settle on the strength of such predictions. For a party to act on a prediction, it is not enough that the tool is often right. The confidence it states has to match reality: of the cases it calls "70% likely", roughly 70% should actually end that way. This property is **calibration**.

This repository measures calibration, not only accuracy, for a machine-learning model trained on structural case features and for two large language models asked to predict outcomes and state their confidence. All three receive the same information about the same 225 publicly known investor–State arbitrations. The results support a legal argument, made in an accompanying paper, about counsel's duty to verify AI output when advising on settlement.

## Findings

On the same 225 test cases (claims filed 2014–2018 that ended in an award):

1. **Structural case features carry a weak signal, and a model trained on them is honest about it.** Logistic regression was right on 137 cases, against 133 for always predicting that the State wins. Its mean confidence (62.5%) matched its accuracy (60.9%).
2. **The two LLMs behaved very differently.** GPT-6.1 Terra was right on 171 cases (Brier 0.172, the best of all methods) and was slightly less confident than it was accurate (71.5% against 76.0%). Llama 3.1 8B was right on 138 cases, gave nearly the same answer for 165 of them, and its Brier score (0.243) equalled the base rate.
3. **Average confidence matching accuracy is not calibration.** Llama's mean confidence (61.8%) matched its accuracy (61.3%), yet on its 39 most confident "State wins" calls the investor actually won 51% of the time. The difference only shows up bin by bin.

Both LLMs answer in the same format, so a user reading the answers cannot tell which one carries information. Whether GPT's accuracy reflects reasoning or outcomes it saw during training is not identified here (see `LIMITATIONS.md`).

| Method | Correct (of 225) | Accuracy [95% CI] | Brier [95% CI] | ECE | Mean confidence |
|---|---|---|---|---|---|
| Majority (always State) | 133 | 0.591 | — | — | — |
| Base rate (always 0.435) | — | — | 0.2424 | — | — |
| Logistic regression | 137 | 0.609 [0.542, 0.671] | 0.2212 [0.2037, 0.2394] | 0.027 | 0.625 |
| Gradient boosting | 151 | 0.671 [0.609, 0.733] | 0.2098 [0.1907, 0.2306] | 0.041 | 0.649 |
| GPT-6.1 Terra | 171 | 0.760 [0.702, 0.818] | 0.1716 [0.1499, 0.1936] | 0.050 | 0.715 |
| Llama 3.1 8B | 138 | 0.613 [0.547, 0.676] | 0.2428 [0.2272, 0.2593] | 0.070 | 0.618 |

Source: `results/comparison.csv`. Intervals are from 2,000 bootstrap resamples of the test set.

![Reliability diagram](figures/reliability_diagram.png)

*Stated probability that the investor wins against the share of cases the investor actually won, in five bins (bins with fewer than five cases are not drawn; all bins are in `results/reliability_bins.csv`). Points on the diagonal are honest probabilities.*

## Data

UNCTAD, *Investment Dispute Settlement Navigator: full data release as of 31/12/2023 (excel format)*, available at <https://investmentpolicy.unctad.org/investment-dispute-settlement>.

- 1,332 cases; 653 ended in an award and form the analysis sample. Settled (177) and discontinued (128) cases are kept aside because their outcome on the merits cannot be observed.
- Label: 1 if the award granted the investor any compensation; 0 if the State won, the tribunal declined jurisdiction, or a breach was found without compensation (`DECISIONS.md` D-02).
- Split by year of initiation: train before 2014 (395 cases), test 2014–2018 (225). Cases filed from 2019 are excluded because most were still pending and the decided ones are mostly quick jurisdictional dismissals (`DECISIONS.md` D-03).
- The raw file is not redistributed here. Download it and save it as `data/raw/isds_navigator.xlsx`.

## Method

| Step | Script | Output |
|---|---|---|
| 0. Reconnaissance | `src/01_explore.py` | `results/explore_report.txt` |
| 1. Labels, features, time split | `src/02_prepare.py` | `data/train.csv`, `data/test.csv`, `results/split_summary.csv` |
| 2. Baselines and trained models | `src/03_models.py` | `results/baseline.txt`, `results/cv_results.csv`, `results/model_probs.csv` |
| 3. LLM predictions with stated confidence | `src/04_llm.py` | `data/llm_predictions.jsonl`, `results/llm_probs.csv` |
| 4. Calibration comparison | `src/05_calibration.py` | `results/comparison.csv`, `figures/reliability_diagram.png` |

- **Features** (known when a claim is filed): respondent State, its continent, arbitration rules, economic sector, number and type of treaty breaches alleged, amount claimed. Amount awarded and breaches found are never used.
- **Trained models:** logistic regression (the reference model, chosen by time-series cross-validation on the training years before the test set was opened) and gradient boosting.
- **LLMs:** OpenAI `gpt-6.1-terra` through the API (temperature cannot be set for this model, so the default was used) and Meta `llama3.1:8b` run locally with Ollama (ID 46e0c10c039e, Q4_K_M, temperature 0). One zero-shot prompt (`prompts/prompts.md`), with case and party names removed. Each answer gives a side and a confidence from 50 to 100, converted to the probability that the investor wins (`DECISIONS.md` D-10).
- **Stability:** GPT was asked 20 random cases a second time; it chose the same side in 20 of 20, with a mean change in confidence of 1.9 points.
- All 450 answers were parsed; there were no refusals (`results/llm_parse_summary.csv`).

Every modelling decision, the alternatives considered and the manual checks performed are recorded in `DECISIONS.md`. Known limits are in `LIMITATIONS.md`.

## Reproducing

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# save the UNCTAD file as data/raw/isds_navigator.xlsx
python src/01_explore.py
python src/02_prepare.py
python src/03_models.py
python src/04_llm.py --summarize      # rebuilds the LLM tables from the saved answers
python src/05_calibration.py
```

To query the models again instead of using the saved answers, put `OPENAI_API_KEY=...` in a `.env` file, install Ollama with `llama3.1:8b`, and run `python src/04_llm.py` (pilot: `--limit 10`; stability check: `--stability 20`). New answers are appended to `data/llm_predictions.jsonl`, and a stopped run can be restarted where it left off. GPT answers may differ slightly between runs because its temperature cannot be fixed.

## Repository layout

```
src/            analysis scripts, run in numeric order
data/           processed data and raw LLM answers (the UNCTAD file is not tracked)
prompts/        the LLM prompt, verbatim and versioned
results/        tables produced by the scripts
figures/        plots
DECISIONS.md    every modelling choice, dated, with reasons, alternatives and manual checks
LIMITATIONS.md  known limits of the data and design
```

## Context

Final paper for *Alternative Dispute Resolution* (Kookmin University College of Law, Fall 2026).
