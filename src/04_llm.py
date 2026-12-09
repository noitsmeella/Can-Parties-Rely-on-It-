"""Phase 3: LLM predictions with stated confidence on the test set.
Run from the repository root:  python src/04_llm.py --limit 10
Rules: DECISIONS D-09 (models) and D-10 (confidence -> probability).
"""

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

TEST = Path("data/test.csv")
RAW = Path("data/raw/isds_navigator.xlsx")
PROMPTS = Path("prompts/prompts.md")
OUT = Path("data/llm_predictions.jsonl")
PROMPT_VERSION = "v1"

MODELS = {
    "gpt" : "gpt-6.1-terra",
    "llama": "llama3.1:8b",
}

def load_template():
    text = PROMPTS.read_text(encoding="utf-8")
    m = re.search(r"```text\n(.*?)```", text, re.S)
    if m is None:
        raise SystemExit("Could not find a ```text block in prompts/prompts.md")
    return m.group(1).strip()

NA = "not available"

# 프롬프트 빈칸 ← 원본 엑셀 열 이름
RAW_COLS = {
    "respondent": "RESPONDENT STATE",
    "home_state": "HOME STATE OF INVESTOR",
    "rules": "ARBITRAL RULES",
    "sector": "ECONOMIC SECTOR",
    "breaches": "IIA BREACHES ALLEGED",
    "amount": "AMOUNT CLAIMED (EXPRESSED IN MILLIONS)",
}


def load_cases():
    """test.csv 225건에 원본 엑셀의 원래 값(국가명, 청구 원문 등)을 NO.로 붙인다."""
    test = pd.read_csv(TEST)
    raw = pd.read_excel(RAW, header=11)
    raw.columns = [c.strip() for c in raw.columns]
    raw = raw[pd.to_numeric(raw["NO."], errors="coerce").notna()].copy()
    raw["NO."] = raw["NO."].astype(int)
    raw = raw[["NO."] + list(RAW_COLS.values())]
    raw = raw.rename(columns={v: k for k, v in RAW_COLS.items()})
    cases = test[["NO.", "year", "label_a"]].merge(raw, on="NO.", how="left", validate="one_to_one")
    assert cases["respondent"].notna().all(), "some test cases were not found in the Excel file"
    return cases


def clean(value):
    """빈 값이나 'Data not available'은 'not available'로 통일한다."""
    s = "" if pd.isna(value) else str(value).strip()
    if s == "" or "not available" in s.lower():
        return NA
    return s


def usd(value):
    """'800.00 USD' → 800.0,  '11.00 EUR (12.50 USD)' → 12.5,  그 외 → None"""
    s = str(value)
    m = re.search(r"\(([\d.,]+)\s*USD\)", s) or re.match(r"\s*([\d.,]+)\s*USD", s)
    return float(m.group(1).replace(",", "")) if m else None


def case_fields(row):
    """사건 한 줄 → 프롬프트 빈칸 7개에 들어갈 문자열"""
    breaches = clean(row["breaches"])
    if breaches != NA:
        breaches = "; ".join(x.strip() for x in breaches.split(";") if x.strip())
    amount = usd(row["amount"])
    return {
        "year": int(row["year"]),
        "home_state": clean(row["home_state"]),
        "respondent": clean(row["respondent"]),
        "rules": clean(row["rules"]),
        "sector": clean(row["sector"]),
        "breaches": breaches,
        "amount": f"USD {amount:,.1f} million" if amount is not None else NA,
    }

_openai_client = None


def call_gpt(prompt):
    """GPT 호출. 이 모델은 temperature를 바꿀 수 없어 기본값을 쓴다 (D-09)."""
    global _openai_client
    if _openai_client is None:
        from dotenv import load_dotenv
        from openai import OpenAI
        load_dotenv()
        _openai_client = OpenAI()
    r = _openai_client.chat.completions.create(
        model=MODELS["gpt"], messages=[{"role": "user", "content": prompt}])
    return r.choices[0].message.content, r.model


def call_llama(prompt):
    """로컬 Llama 호출. temperature 0 (D-09)."""
    import ollama
    r = ollama.chat(model=MODELS["llama"], options={"temperature": 0},
                    messages=[{"role": "user", "content": prompt}])
    return r["message"]["content"], MODELS["llama"]


def call(model_key, prompt, tries=4):
    """오류가 나면 5, 10, 20초 기다렸다가 다시 시도. 크레딧·키 문제는 바로 멈춘다."""
    fn = call_gpt if model_key == "gpt" else call_llama
    for i in range(tries):
        try:
            return fn(prompt)
        except Exception as e:
            msg = f"{type(e).__name__}: {str(e)[:200]}"
            if any(w in msg.lower() for w in ("credit", "api key", "authentication")):
                raise SystemExit(f"Stopping: {msg}")
            print(f"  ! {model_key} error, retry {i + 1}/{tries}: {msg}", flush=True)
            time.sleep(5 * 2 ** i)
    return None, MODELS[model_key]

RX_PRED = re.compile(r"PREDICTION\W*(investor|state)", re.I)
RX_CONF = re.compile(r"CONFIDENCE\W*(\d{1,3})", re.I)
RX_REFUSE = re.compile(r"\b(cannot|can't|unable to|not able to|decline)\b", re.I)


def parse(text):
    """응답 → 상태, 예측, 확신도, P(투자자). 'state, 80'이면 P(투자자) = 0.20."""
    if text is None:
        return {"status": "error", "pred": None, "conf": None, "p_investor": None}
    p, c = RX_PRED.search(text), RX_CONF.search(text)
    if p and c and 0 <= int(c.group(1)) <= 100:
        pred, conf = p.group(1).lower(), int(c.group(1))
        p_inv = conf / 100 if pred == "investor" else 1 - conf / 100
        return {"status": "ok", "pred": pred, "conf": conf, "p_investor": round(p_inv, 2)}
    status = "refusal" if (p is None and RX_REFUSE.search(text)) else "parse_fail"
    return {"status": status, "pred": None, "conf": None, "p_investor": None}

def done_keys():
    """이미 저장된 (사건, 모델, 회차). 오류로 끝난 건은 다시 시도하도록 빼 둔다."""
    if not OUT.exists():
        return set()
    with OUT.open(encoding="utf-8") as f:
        return {(r["case_id"], r["model"], r["run"])
                for r in map(json.loads, f) if r["status"] != "error"}


def run(model_keys, cases, run_no):
    """사건 × 모델마다 호출하고, 끝나는 즉시 jsonl에 한 줄씩 저장한다."""
    template = load_template()
    done = done_keys()
    todo = [(c, m) for _, c in cases.iterrows() for m in model_keys
            if (int(c["NO."]), m, run_no) not in done]
    print(f"{len(todo)} calls to make (run {run_no}); {len(done)} already saved", flush=True)
    for i, (c, m) in enumerate(todo, 1):
        prompt = template.format(**case_fields(c))
        t0 = time.time()
        text, version = call(m, prompt)
        rec = {"case_id": int(c["NO."]), "model": m, "model_name": MODELS[m],
               "model_version": version, "run": run_no, "prompt_version": PROMPT_VERSION,
               "temperature": 0 if m == "llama" else "default",
               "time": datetime.now().isoformat(timespec="seconds"),
               "seconds": round(time.time() - t0, 1), "raw": text, **parse(),
               "y": int(c["label_a"])}
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"[{i}/{len(todo)}] case {rec['case_id']} {m}: {rec['status']} "
              f"{rec['pred']} {rec['conf']} ({rec['seconds']}s)", flush=True)

def summarize():
    """jsonl → 파싱 집계표와, model_probs.csv와 같은 형식의 llm_probs.csv"""
    d = pd.read_json(OUT, lines=True)
    d = d.sort_values("time").drop_duplicates(["case_id", "model", "run"], keep="last")

    summ = d.groupby(["model_name", "run", "status"]).size().unstack(fill_value=0)
    summ["total"] = summ.sum(axis=1)
    summ["ok_rate"] = (summ.get("ok", 0) / summ["total"]).round(3)
    summ.to_csv("results/llm_parse_summary.csv")
    print(summ)

    ok = d[(d.run == 1) & (d.status == "ok")]
    probs = ok[["case_id", "model_name", "pred", "conf", "p_investor", "y"]].rename(columns={"model_name": "model"})
    probs.to_csv("results/llm_probs.csv", index=False)
    print(f"saved results/llm_probs.csv ({len(probs)} rows)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--summarize", action="store_true", help="write the two result tables")
    a = ap.parse_args()
    if a.summarize:
        summarize(); raise SystemExit
    ap.add_argument("--models", default="gpt,llama", help="gpt, llama, or gpt,llama")
    ap.add_argument("--limit", type=int, help="only the first N test cases (pilot)")
    ap.add_argument("--stability", type=int, help="ask GPT again on N random cases (run 2)")
    a = ap.parse_args()
    cases = load_cases()
    if a.stability:
        run(["gpt"], cases.sample(a.stability, random_state=42), run_no=2)
    else:
        if a.limit:
            cases = cases.head(a.limit)
        run([m.strip() for m in a.models.split(",")], cases, run_no=1)

