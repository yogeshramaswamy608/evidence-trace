"""docs/breakdowns.json must be what scripts/write_breakdowns.py computes from the committed files."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import write_breakdowns as wb  # noqa: E402


def test_breakdowns_are_current():
    saved = json.loads((ROOT / "docs/breakdowns.json").read_text(encoding="utf-8"))
    assert wb.by_claim_type() == saved["rq1_by_claim_type"]
    assert wb.per_model("data/rq2/judge/bundle_corrected_judge.jsonl") == saved["rq2_per_agent_model"]["full_verifier_corrected"]
    assert wb.per_model("data/rq2/baseline/bundle_corrected_baseline.jsonl") == saved["rq2_per_agent_model"]["link_blind_baseline_corrected"]
    cost = wb.judge_cost("data/rq2/judge/summary.jsonl", "data/rq2/judge/bundle_corrected_judge_log.jsonl.gz", 300)
    assert cost == saved["judge_cost"]["full_verifier_corrected"]
