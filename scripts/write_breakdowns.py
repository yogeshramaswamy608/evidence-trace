"""Descriptive breakdowns that manuscript 1.0 of paper 3 reports beside the frozen numbers.

These breakdowns were planned in the manuscript's evaluation plan (Sections 6.1 and 6.2 of draft 0.6) and are
not among the four analyses of docs/preregistration.md, so they are computed after the freeze of
docs/confirmatory.md, from the committed files only, and are descriptive. No file listed in
docs/confirmatory_hashes.txt is read in a new way or changed.

1. RQ1 by claim type (observation, inference, root cause): the same rates and cluster bootstrap as
   scripts/analyze_labels.py, with the claim type taken from data/rq2/bundle_corrected.jsonl.
2. RQ2 per agent model: the full verifier and the link-blind baseline on the test claims, corrected records,
   scored by the cell function of scripts/rq2_score.py, for the claims of each agent model apart.
3. Judge cost: calls, tokens (thinking included in output) and dollars from the committed run summaries, per
   claim; wall-clock seconds from the first to the last logged reply of each pass, per call and per claim.

Run: python scripts/write_breakdowns.py   (writes docs/breakdowns.json and docs/breakdowns.md)
"""
from __future__ import annotations

import gzip
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import analyze_labels  # noqa: E402
from rq2_score import cell, norm  # noqa: E402


def jl(path: str) -> list[dict]:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(ROOT / path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def by_claim_type() -> dict:
    ctype = {b["key"]: b["type"] for b in jl("data/rq2/bundle_corrected.jsonl")}
    rows = analyze_labels.load(str(ROOT / "data/labels/human_labels.jsonl"))
    for r in rows:
        if not r["is_gold"]:
            assert r["key"] in ctype, r["key"]
    return analyze_labels.rq1(rows, lambda r: ctype[r["key"]])


def per_model(verifier_path: str) -> dict:
    human = {r["key"]: norm(r["label"]) for r in jl("data/labels/human_labels.jsonl")}
    rows = []
    for v in jl(verifier_path):
        if v.get("split") != "test" or human[v["key"]] == "not_checkable":
            continue
        rows.append({"key": v["key"], "run_id": v["run_id"], "human": human[v["key"]],
                     "verifier": v["verifier_label"], "model": v["model"]})
    assert len(rows) == 199, len(rows)
    return {m: cell([r for r in rows if r["model"] == m]) for m in sorted({r["model"] for r in rows})}


def judge_cost(summary_path: str, log_path: str, claims: int) -> dict:
    s = jl(summary_path)[0]
    assert s["input"] == "data/rq2/bundle_corrected.jsonl"
    log = jl(log_path)
    times = sorted(datetime.fromisoformat(x["utc"]) for x in log)
    seconds = (times[-1] - times[0]).total_seconds()
    thinking = sum((x["response"].get("usage", {}).get("output_tokens_details") or {}).get("thinking_tokens", 0)
                   for x in log)
    u = s["usage"]
    assert u["calls"] == len(log), (u["calls"], len(log))
    return {"claims": claims, "calls": u["calls"], "input_tokens": u["input_tokens"],
            "output_tokens": u["output_tokens"], "thinking_tokens_in_output": thinking,
            "cost_usd": s["cost_usd"], "logged_replies": len(log), "first_reply_utc": times[0].isoformat(),
            "last_reply_utc": times[-1].isoformat(), "seconds_first_to_last_reply": round(seconds, 1),
            "per_claim": {"calls": round(u["calls"] / claims, 2),
                          "input_tokens": round(u["input_tokens"] / claims, 1),
                          "output_tokens": round(u["output_tokens"] / claims, 1),
                          "cost_usd": round(s["cost_usd"] / claims, 4),
                          "seconds": round(seconds / claims, 2)},
            "seconds_per_call": round(seconds / max(1, len(log) - 1), 2)}


def share(c, key):  # the point share printed from the label counts, not from the stored 4-decimal rate (deviation 7)
    from decimal import Decimal, ROUND_HALF_UP
    lab = c["labels"]
    k = lab.get("unsupported", 0) + lab.get("contradicted", 0) if key == "unsupported_or_contradicted" else lab.get(key, 0)
    assert abs(k / c["checkable"] - c[key]["rate"]) < 0.0001, (key, k, c["checkable"], c[key]["rate"])
    return str((Decimal(100 * k) / Decimal(c["checkable"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) + "%"


def pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def ci(c: list) -> str:
    return f"{c[0] * 100:.1f} to {c[1] * 100:.1f}"


def main() -> int:
    out = {
        "rq1_by_claim_type": by_claim_type(),
        "rq2_per_agent_model": {
            "full_verifier_corrected": per_model("data/rq2/judge/bundle_corrected_judge.jsonl"),
            "link_blind_baseline_corrected": per_model("data/rq2/baseline/bundle_corrected_baseline.jsonl"),
        },
        "judge_cost": {
            "full_verifier_corrected": judge_cost("data/rq2/judge/summary.jsonl",
                                                  "data/rq2/judge/bundle_corrected_judge_log.jsonl.gz", 300),
            "link_blind_baseline_corrected": judge_cost("data/rq2/baseline/summary.jsonl",
                                                        "data/rq2/baseline/bundle_corrected_baseline_log.jsonl.gz", 300),
        },
    }
    (ROOT / "docs/breakdowns.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    md = ["# Paper 3: descriptive breakdowns beside the frozen numbers", "",
          "Written by `scripts/write_breakdowns.py` from committed files only; figures in `docs/breakdowns.json`. "
          "These breakdowns were planned in the manuscript's evaluation plan and are not among the four registered "
          "analyses, so they are descriptive and computed after the freeze of `docs/confirmatory.md`. "
          "No hashed file is changed.", "",
          "## RQ1 by claim type", "",
          "Share of checkable claims, 95% cluster bootstrap interval over runs, seed 20261105.", "",
          "| Claim type | Claims | Checkable | Runs | Unsupported | Partly supported | Contradicted | Unsupported or contradicted |",
          "|---|---|---|---|---|---|---|---|"]
    for t, c in out["rq1_by_claim_type"].items():
        md.append(f"| {t} | {c['claims']} | {c['checkable']} | {c['runs']} | "
                  + " | ".join(f"{share(c, k)} ({ci(c[k]['ci95'])})" for k in
                               ("unsupported", "partly_supported", "contradicted", "unsupported_or_contradicted")) + " |")
    md += ["", "## RQ2 per agent model, test claims, corrected records", "",
           "| Verifier | Agent model | Claims | Positives | Precision | Recall | F1 | Kappa |", "|---|---|---|---|---|---|---|---|"]
    for v, models in out["rq2_per_agent_model"].items():
        for m, c in models.items():
            md.append(f"| {v} | {m} | {c['claims']} | {c['positives']} | {pct(c['precision']['value'])} "
                      f"({ci(c['precision']['ci95'])}) | {pct(c['recall']['value'])} ({ci(c['recall']['ci95'])}) | "
                      f"{c['f1']['value']:.2f} | {c['kappa']:.2f} |")
    md += ["", "## Judge cost, corrected records, 300 sampled claims", "",
           "Thinking tokens are part of the output tokens. Seconds run from the first to the last logged reply of the pass.", "",
           "| Pass | Calls | Input tokens | Output tokens | Thinking tokens | Cost (USD) | Calls per claim | Tokens per claim (in, out) | Seconds per claim | Seconds per call |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for v, c in out["judge_cost"].items():
        p = c["per_claim"]
        md.append(f"| {v} | {c['calls']} | {c['input_tokens']:,} | {c['output_tokens']:,} | {c['thinking_tokens_in_output']:,} | "
                  f"{c['cost_usd']:.2f} | {p['calls']} | {p['input_tokens']:,}, {p['output_tokens']:,} | {p['seconds']} | {c['seconds_per_call']} |")
    (ROOT / "docs/breakdowns.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(out["judge_cost"], indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
