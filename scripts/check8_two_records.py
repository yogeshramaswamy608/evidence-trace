"""Deviation 8 (declared Dec 7, 2026, before the run): the author's check of Section 8.4 of the paper 3 manuscript.

Usage: python scripts/check8_two_records.py JUDGE IN.jsonl OUT.jsonl [--log LOG.jsonl] [--budget-usd X] [--judge-max-tokens N]
For each Condition A test claim of IN (a bundle of scripts/rq2_prepare.py), the frozen Stage 3 judge
(evtrace.verify.ModelJudge, the frozen prompt, the model and output limit of the judge run of deviation 6) reads
the claim with the first two items of the same ranking that orders the 50-item pool of the link-blind baseline
(evtrace.recover.pool, steps 1 to 3; deviation 3). Nothing else changes from scripts/rq2_baseline.py: no link,
no Stage 1, no Stage 2, the same mapping of the one word to a label. Its 50-item arm is the stored baseline run
(data/rq2/baseline/bundle_corrected_baseline.jsonl). Spending stops before a claim once the estimate reaches the
budget. Nothing here reads a human label. One run; its result is exploratory.
"""
import argparse
import json

from evtrace import verify

PRICE_IN, PRICE_OUT = 4.0, 20.0
LABEL = {"contradicts": "contradicted", "unrelated": "unsupported", "entails": "supported", "partly": "partly_supported"}
K = 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("judge")
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--log")
    ap.add_argument("--budget-usd", type=float, default=0.0)
    ap.add_argument("--judge-max-tokens", type=int, default=4096)
    a = ap.parse_args()
    judge = verify.ModelJudge(a.judge, log_path=a.log, max_tokens=a.judge_max_tokens)
    stopped = not_checkable = errors = n = 0
    with open(a.inp, encoding="utf-8") as fh, open(a.out, "w", encoding="utf-8") as out:
        for line in fh:
            row = json.loads(line)
            if row.get("split") != "test" or row.get("condition") != "A":
                continue
            n += 1
            res = {k: row[k] for k in ("key", "run_id", "claim_id", "split", "condition", "model", "self_report", "link_source") if k in row}
            claim = next(c for c in row["record"]["claims"] if c["claim_id"] == row["claim_id"])
            if claim["type"] == "recommendation":
                not_checkable += 1
                res.update({"verifier_label": None, "reasons": ["NOT_CHECKABLE"]})
            else:
                u = judge.usage
                if (u["input_tokens"] * PRICE_IN + u["output_tokens"] * PRICE_OUT) / 1e6 >= a.budget_usd:
                    stopped += 1
                    res.update({"verifier_label": None, "reasons": ["NOT_RUN_BUDGET"]})
                else:
                    try:
                        verdict = judge(claim, row["pool"][:K])
                        res.update({"verifier_label": LABEL[verdict], "reasons": [f"TWO_RECORDS_{verdict.upper()}"]})
                    except Exception as e:  # an API error is counted, never retried, so the run stays one run
                        errors += 1
                        res.update({"verifier_label": None, "reasons": ["JUDGE_ERROR", str(e)[:120]]})
            out.write(json.dumps(res, sort_keys=True) + "\n")
    usage = judge.usage
    print(json.dumps({"input": a.inp, "judge": a.judge, "check": "deviation 8, first two ranked records", "claims": n,
                      "judge_errors": errors, "not_checkable": not_checkable, "not_run_budget": stopped, "usage": usage,
                      "cost_usd": round((usage["input_tokens"] * PRICE_IN + usage["output_tokens"] * PRICE_OUT) / 1e6, 4)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
