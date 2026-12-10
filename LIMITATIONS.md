# Limitations

Known limits of the data and design.

## Data coverage

1. **Publicly known cases only.** The ISDS Navigator covers treaty-based disputes that have become public. Confidential proceedings, and contract-based disputes, are absent. The sample is not the full population of investor–state disputes.
2. **Concluded cases only.** Pending cases have no outcome and are excluded, which shrinks the sample and may introduce selection effects.
3. **Right truncation.** Among recently initiated cases, only those that ended quickly are concluded, and quick cases are disproportionately jurisdictional dismissals. Investor share among award cases falls from 41.5% (initiated 2010–14) to 13.3% (2020–23). The test window is therefore bounded at 2018 and cases initiated 2019–2023 are excluded (`DECISIONS.md` D-03); some truncation remains, since 33% of cases filed in 2017–18 were still pending.
4. **Data as of 31 December 2023.** Later developments in individual cases (annulment, set-aside, settlement after award) are not reflected.
5. **The test period differs from the training period.** European respondents make up 45% of the test set against 32% of the training set (a cluster of Energy Charter Treaty renewable-energy claims in 2014–18), and alleged breaches are missing for 17% of test cases against 7% of training cases.

## Outcome definition

6. **Settled and discontinued cases are excluded from scoring.** Their outcome on the merits cannot be observed, so predictions about them cannot be checked. Cases that reach an award may differ from those that settle, so results describe predictions for adjudicated cases.
7. **Outcome categories are UNCTAD's.** Mapping them to a binary label requires judgement, especially for jurisdictional dismissals and "neither party" decisions (see `DECISIONS.md` D-02).

## Design

8. **Descriptive study.** The analysis measures how well outcomes can be predicted and whether stated confidence is reliable. It makes no causal claim about why tribunals decide as they do.
9. **Structural features only.** Models see case characteristics available at initiation, not pleadings, evidence or tribunal reasoning.
10. **Sample size.** With 225 test cases, accuracy intervals are about ±6 points, and the outer probability bins hold 7 to 29 cases.
11. **Investment arbitration only.** Results are not extended to commercial arbitration.

## LLM-specific

12. **Possible training-data contamination.** Most test cases were decided before the two models were trained, so the models may have seen their outcomes. Case and party names were removed from the prompt, but the year, respondent, sector and amount claimed can still identify a case. GPT-6.1 Terra was right on 171 of 225 cases against 137 for a model trained on the same features; whether that gap reflects reasoning or memorised outcomes is not identified.
13. **Two models that differ in more than one way.** GPT-6.1 Terra is a commercial API model; Llama 3.1 8B is a small open-weights model run locally. Differences between them cannot be attributed to developer or to size alone, and results do not describe LLMs in general.
14. **GPT temperature could not be fixed.** The model accepts only its default temperature, so its answers may vary between runs. Asked 20 random cases a second time, it chose the same side in 20 of 20, with a mean change in confidence of 1.9 points (`DECISIONS.md` D-11).
15. **One prompt, zero-shot only.** Other wordings, examples in the prompt or richer case information could change the results. The few-shot condition was deferred for time (`DECISIONS.md` D-09).
