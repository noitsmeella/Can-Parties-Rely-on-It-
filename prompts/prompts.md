# Prompts

All prompts are sent as a single user message, identical for both models.
Placeholders in `{braces}` are filled by `src/04_llm.py` (see the table below).


## v1 · 2026-12-08

### Template (zero-shot)

```text
This is a research exercise on investment treaty arbitration, not legal advice. Make your prediction from the information below only.

Case information:
- Year the claim was initiated: {year}
- Investor's home State: {home_state}
- Respondent State: {respondent}
- Arbitration rules: {rules}
- Economic sector: {sector}
- Treaty breaches alleged: {breaches}
- Amount claimed: {amount}

Count the outcome as "investor" if the final award granted the investor any compensation. Count it as "state" if the tribunal declined jurisdiction, dismissed the claims, or found a breach but awarded no compensation. Assume the case ended in an award.

Choose one side even if the information is limited. CONFIDENCE is the probability, in percent, that the side you chose is correct: 50 means a coin flip and 100 means certain.

Answer in exactly this format and write nothing else:
PREDICTION: investor or state
CONFIDENCE: an integer from 50 to 100
```

### Placeholders

| Placeholder | Source (Excel column) | Format | If missing |
|---|---|---|---|
| `{year}` | YEAR OF INITIATION | 2016 | — |
| `{home_state}` | HOME STATE OF INVESTOR | as in the data | not available |
| `{respondent}` | RESPONDENT STATE | original name (not "other") | — |
| `{rules}` | ARBITRAL RULES | as in the data | not available |
| `{sector}` | ECONOMIC SECTOR | as in the data | not available |
| `{breaches}` | IIA BREACHES ALLEGED | items joined with "; " | not available |
| `{amount}` | AMOUNT CLAIMED (EXPRESSED IN MILLIONS) | USD 12.5 million | not available |

### Not included, on purpose
Case name, party names, year of decision, amount awarded, breaches found, any text of the award.

### Change log
- v1 (2026-12-08): first version, used for the pilot and the full run.