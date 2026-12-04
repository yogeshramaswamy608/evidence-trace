"""Label reliability (preregistration, item 4): the author's blind re-code of 60 claims against his first labels.

Inputs: data/labels/human_labels.jsonl (first labels), data/labels/recode.jsonl (re-code answers),
data/labels/recode_key.json (re-code key to first key), data/labels/self_report_keys.json (19 keys, P5 b).
Output: a JSON summary on stdout. Kappa from evtrace.stats; the bootstrap resamples claims, seed 20261105.
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter

from evtrace import stats


def load_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def norm(label: str) -> str:
    return label.strip().lower().replace(" ", "_")


def summary(pairs: list[tuple[str, str]], reps: int = 2000, seed: int = 20261105) -> dict:
    first, second = [a for a, _ in pairs], [b for _, b in pairs]
    rng = random.Random(seed)
    draws = []
    for _ in range(reps):
        sample = [pairs[rng.randrange(len(pairs))] for _ in pairs]
        a, b = [x for x, _ in sample], [y for _, y in sample]
        if len(set(a) | set(b)) > 1:  # kappa is undefined when one label fills both passes
            draws.append(stats.cohen_kappa(a, b))
    draws.sort()
    lo, hi = draws[int(0.025 * len(draws))], draws[int(0.975 * len(draws)) - 1]
    return {
        "n": len(pairs),
        "agree": sum(a == b for a, b in pairs),
        "kappa": round(stats.cohen_kappa(first, second), 4),
        "kappa_ci95": [round(lo, 4), round(hi, 4)],
        "first_label_shares": dict(sorted(Counter(first).items())),
        "table": {f"{a} -> {b}": n for (a, b), n in sorted(Counter(pairs).items())},
    }


def main(labels: str = "data/labels/human_labels.jsonl", recode: str = "data/labels/recode.jsonl",
         key: str = "data/labels/recode_key.json", self_reports: str = "data/labels/self_report_keys.json") -> int:
    first = {r["key"]: r["label"] for r in load_jsonl(labels)}
    to_first = {c["recode_key"]: c["first_key"] for c in json.load(open(key, encoding="utf-8"))["claims"]}
    answers = load_jsonl(recode)
    assert len(answers) == 60 and len({r["key"] for r in answers}) == 60, "expected 60 re-code answers"
    sr = set(json.load(open(self_reports, encoding="utf-8"))["keys"])
    pairs = [(first[to_first[r["key"]]], norm(r["label"])) for r in answers]
    keep = [(first[to_first[r["key"]]], norm(r["label"])) for r in answers if to_first[r["key"]] not in sr]
    result = {
        "all": summary(pairs),
        "without_self_reports": summary(keep),
        "self_reports_in_recode": sorted(r["key"] for r in answers if to_first[r["key"]] in sr),
        "evidence_ids_unconfirmed": sorted(r["key"] for r in answers if r["evids"] == "Unconfirmed for this run"),
        "saved_more_than_once": {r["key"]: r["version"] for r in answers if r["version"] > 1},
        "rule": "kappa below 0.6 means one rubric revision and a full relabel",
    }
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
