"""Phase 4: compare calibration of the trained models and the LLMs on the same test cases.
Run from the repository root after `python src/04_llm.py --summarize`.
Writes results/comparison.csv, results/reliability_bins.csv and figures/reliability_diagram.png.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from metrics import brier, ece, bootstrap_ci

ml = pd.read_csv("results/model_probs.csv")      # logreg, gbm
llm = pd.read_csv("results/llm_probs.csv")      # gpt-6.1-terra, llama3.1:8b (run 1)

# [pred] column (if >= 0.5, investor)
ml["pred"] = np.where(ml.p_investor >= 0.5, "investor", "state")
both = pd.concat([ml, llm], ignore_index=True)

# only compare that both models answered (D-10), 225 test cases
common = set(ml.case_id)
for m, g in llm.groupby("model"):
    common &= set(g.case_id)
both = both[both.case_id.isin(common)]
print(f"comparison set: {len(common)} test cases")

acc_fn = lambda y, p: float(np.mean((np.asarray(p) >= 0.5) == (np.asarray(y) == 1)))

rows = []
for m, g in both.groupby("model"):
    y, p = g.y.to_numpy(), g.p_investor.to_numpy()
    hit = (g.pred == "investor").to_numpy() == (y == 1)       # 정확도는 고른 쪽으로 센다
    conf = np.maximum(p, 1 - p)                                # 고른 쪽의 확률
    acc_lo, acc_hi = bootstrap_ci(acc_fn, y, p)
    br_lo, br_hi = bootstrap_ci(brier, y, p)
    rows.append({"model": m, "n": len(g), "correct": int(hit.sum()),
                 "accuracy": round(hit.mean(), 3), "acc_ci": f"[{acc_lo:.3f}, {acc_hi:.3f}]",
                 "brier": round(brier(y, p), 4), "brier_ci": f"[{br_lo:.4f}, {br_hi:.4f}]",
                 "ece": round(ece(y, p), 4),
                 "mean_confidence": round(conf.mean(), 3),
                 "confidence_minus_accuracy": round(conf.mean() - hit.mean(), 3),
                 "investor_predictions": int((g.pred == "investor").sum())})

y_ref = both.drop_duplicates("case_id").y.to_numpy()
rows.append({"model": "majority (always State)", "n": len(y_ref),
             "correct": int((y_ref == 0).sum()), "accuracy": round((y_ref == 0).mean(), 3)})
rows.append({"model": "base rate (always 0.435)", "n": len(y_ref),
             "brier": round(brier(y_ref, np.full(len(y_ref), 0.435)), 4)})

comp = pd.DataFrame(rows)
comp.to_csv("results/comparison.csv", index=False)
print(comp.to_string(index=False))

#reliability diagram
COLORS = {"logreg": "#2a78d6", "gpt-6.1-terra": "#eb6834", "llama3.1:8b": "#1baf7a"}
LABELS = {"logreg": "Logistic regression", "gpt-6.1-terra": "GPT-6.1 Terra", "llama3.1:8b": "Llama 3.1 8B"}
MARKERS = {"logreg": "o", "gpt-6.1-terra": "s", "llama3.1:8b": "^"}
edges = np.linspace(0, 1, 6)                                   # 5구간: 0-0.2, 0.2-0.4, ...

bins = []
fig, ax = plt.subplots(figsize=(4.8, 4.8))
ax.plot([0, 1], [0, 1], color="#8a8984", lw=1, ls=(0, (3, 2)), label="Perfectly calibrated")
for m in COLORS:
    g = both[both.model == m]
    p, y = g.p_investor.to_numpy(), g.y.to_numpy()
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, 4)
    pts = []
    for b in range(5):
        k = idx == b
        if k.sum():
            bins.append({"model": m, "bin": f"{edges[b]:.1f}-{edges[b+1]:.1f}", "n": int(k.sum()),
                         "mean_stated": round(p[k].mean(), 3), "observed": round(y[k].mean(), 3)})
        if k.sum() >= 5:                                        # 5건 미만 구간은 그리지 않는다
            pts.append((p[k].mean(), y[k].mean()))
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=COLORS[m], marker=MARKERS[m], lw=2, ms=7, label=LABELS[m])

ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal")
ax.set_xlabel("Stated probability the investor wins")
ax.set_ylabel("Observed share the investor won")
ax.set_title(f"Reliability on the same {len(common)} test cases", loc="left", fontsize=10)
ax.grid(color="#e6e5e0", lw=0.6)
ax.legend(frameon=False, fontsize=8, loc="upper left")
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig("figures/reliability_diagram.png", dpi=200)
pd.DataFrame(bins).to_csv("results/reliability_bins.csv", index=False)
print("saved figures/reliability_diagram.png and results/reliability_bins.csv")