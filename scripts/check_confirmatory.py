"""Check the frozen confirmatory numbers of paper 3 (docs/confirmatory.md).

1. Every file in docs/confirmatory_hashes.txt has the sha256 written there.
2. Every analysis script runs again on the committed data and gives back every committed number.
   rq2_score.py now also prints a paired comparison (paired_vs_first) that the committed RQ2 files predate;
   every number the committed files hold must come back the same. The exploratory self-report split of RQ1
   is rebuilt from the published self-report keys.
3. docs/results.md and docs/confirmatory.md are what their writers produce from the result files.
Run from the repository root: python scripts/check_confirmatory.py. Exits 0 only when everything matches.
"""
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter

J, B, O, L = "data/rq2/judge/", "data/rq2/baseline/", "data/rq2/out/", "data/labels/human_labels.jsonl"
RUNS = {
    "docs/results_rq1.json": ["scripts/analyze_labels.py"],
    "docs/results_rq3.json": ["scripts/analyze_runs.py"],
    "docs/reliability.json": ["scripts/recode_kappa.py"],
    "docs/exact_bounds.json": ["scripts/exact_bounds.py", "docs/results_rq1.json"],
    "docs/rq2_test.json": ["scripts/rq2_score.py", "test", L, J + "bundle_corrected_judge.jsonl",
                           J + "bundle_registered_judge.jsonl", O + "bundle_corrected_stage2.jsonl"],
    "docs/rq2_dev.json": ["scripts/rq2_score.py", "dev", L, J + "bundle_corrected_judge.jsonl", O + "bundle_corrected_stage2.jsonl"],
    "docs/rq2_baseline_test.json": ["scripts/rq2_score.py", "test", L, B + "bundle_corrected_baseline.jsonl",
                                    B + "bundle_registered_baseline.jsonl"],
    "docs/rq2_baseline_dev.json": ["scripts/rq2_score.py", "dev", L, B + "bundle_corrected_baseline.jsonl",
                                   B + "bundle_registered_baseline.jsonl"],
    "docs/rq2_paired_test_corrected.json": ["scripts/rq2_paired.py", "test", L, J + "bundle_corrected_judge.jsonl",
                                            B + "bundle_corrected_baseline.jsonl"],
    "docs/rq2_paired_test_registered.json": ["scripts/rq2_paired.py", "test", L, J + "bundle_registered_judge.jsonl",
                                             B + "bundle_registered_baseline.jsonl"],
}
NEWER_KEYS = {"paired_vs_first"}  # printed by rq2_score.py since commit e8c2c54, after the RQ2 files were written
EXPLORATORY_RQ1 = {"exploratory_self_report", "exploratory_rq1_without_self_report_by_condition"}
# The secondary regression of RQ3 is a numerical fit (BFGS and a finite-difference Hessian), so its last digit can
# move with the machine's linear-algebra library (seen Dec 4, 2026: the bound 0.3233 came back 0.3232 under another
# OpenBLAS core type). Its numbers must agree within 0.0005 or 1 percent; every other number must agree exactly.
NUMERIC_FIT = {("docs/results_rq3.json", "rq3_glmm")}


def close(a, b):
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)):
        return abs(a - b) <= max(0.0005, 0.01 * abs(b))
    return a == b


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def check_hashes(problems):
    n = 0
    for line in open("docs/confirmatory_hashes.txt", encoding="utf-8"):
        parts = line.split()
        if len(parts) != 2 or len(parts[0]) != 64:
            continue  # the header line
        n += 1
        want, path = parts
        if not os.path.exists(path):
            problems.append(f"missing: {path}")
        elif sha256(path) != want:
            problems.append(f"hash differs: {path}")
    return n


def run(cmd):
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(["src", "scripts", os.environ.get("PYTHONPATH", "")]))
    p = subprocess.run([sys.executable, *cmd], capture_output=True, text=True, env=env)
    if p.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {p.stderr[-300:]}")
    return json.loads(p.stdout)


def check_numbers(problems):
    for out, cmd in RUNS.items():
        old, new = json.load(open(out, encoding="utf-8")), run(cmd)
        skip = EXPLORATORY_RQ1 if out == "docs/results_rq1.json" else set()
        for k in old:
            if k in skip:
                continue
            same = close(new.get(k), old[k]) if (out, k) in NUMERIC_FIT else new.get(k) == old[k]
            if k not in new or not same:
                problems.append(f"{out}: {k} does not come back the same")
        extra = set(new) - set(old) - NEWER_KEYS
        if extra:
            problems.append(f"{out}: the script now prints keys the file lacks: {sorted(extra)}")
    sys.path[:0] = ["src", "scripts"]
    import analyze_labels as a  # the exploratory split, rebuilt from the published keys
    rows = a.load(L)
    keys = set(json.load(open("data/labels/self_report_keys.json", encoding="utf-8"))["keys"])
    self_rep = [r for r in rows if not r["is_gold"] and r["key"] in keys]
    keep = [r for r in rows if r not in self_rep]
    old = json.load(open("docs/results_rq1.json", encoding="utf-8"))
    if old["exploratory_rq1_without_self_report_by_condition"] != a.rq1(keep, lambda r: r["condition"]):
        problems.append("docs/results_rq1.json: the exploratory split does not come back the same")
    ex = old["exploratory_self_report"]
    if ex["n"] != len(self_rep) or ex["labels"] != dict(sorted(Counter(r["label"] for r in self_rep).items())):
        problems.append("docs/results_rq1.json: the self-report counts do not come back the same")


def check_writers(problems):
    for doc, script in [("docs/results.md", "scripts/write_results.py"), ("docs/confirmatory.md", "scripts/write_confirmatory.py")]:
        before = open(doc, encoding="utf-8").read()
        subprocess.run([sys.executable, script], check=True)
        after = open(doc, encoding="utf-8").read()
        if after != before:
            open(doc, "w", encoding="utf-8").write(before)  # leave the committed text in place
            problems.append(f"{doc} is not what {script} writes")


def main():
    problems = []
    n = check_hashes(problems)
    check_numbers(problems)
    check_writers(problems)
    for p in problems:
        print("MISMATCH", p)
    print(f"{n} hashes, {len(RUNS)} result files, 2 written documents checked; {len(problems)} mismatches")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
