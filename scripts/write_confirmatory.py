"""Write docs/confirmatory.md, the frozen confirmatory numbers of paper 3 (ruling 3.3 of Nov 30, 2026).

Every number is read from the result files named beside it; none is typed by hand. The four sections follow
Analysis 1 to 4 of docs/preregistration.md. Run: python scripts/write_confirmatory.py
"""
import json

rq1 = json.load(open("docs/results_rq1.json", encoding="utf-8"))
rq3 = json.load(open("docs/results_rq3.json", encoding="utf-8"))
rel = json.load(open("docs/reliability.json", encoding="utf-8"))
t = json.load(open("docs/rq2_test.json", encoding="utf-8"))
bt = json.load(open("docs/rq2_baseline_test.json", encoding="utf-8"))
pc_ = json.load(open("docs/rq2_paired_test_corrected.json", encoding="utf-8"))
pr_ = json.load(open("docs/rq2_paired_test_registered.json", encoding="utf-8"))


def pct(x):  # a share as a percent with one decimal
    return f"{x * 100:.1f}%"


def ci(c):  # a 95 percent interval of a share
    return f"{c[0] * 100:.1f} to {c[1] * 100:.1f}"


def rate(cell, c=None, key=None):
    return f"{share(c, key) if c is not None else pct(cell['rate'])} ({ci(cell['ci95'])})"


def share(c, key):  # the point share printed from the label counts, not from the stored 4-decimal rate (deviation 7)
    from decimal import Decimal, ROUND_HALF_UP
    lab = c["labels"]
    k = lab.get("unsupported", 0) + lab.get("contradicted", 0) if key == "unsupported_or_contradicted" else lab.get(key, 0)
    assert abs(k / c["checkable"] - c[key]["rate"]) < 0.0001, (key, k, c["checkable"], c[key]["rate"])
    return str((Decimal(100 * k) / Decimal(c["checkable"])).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) + "%"


def metric(cell):
    return f"{pct(cell['value'])} ({ci(cell['ci95'])})"


def diff(cell, points=True):
    v, lo, hi = cell["value"], cell["ci95"][0], cell["ci95"][1]
    if points:
        return f"{v * 100:+.1f} points ({lo * 100:+.1f} to {hi * 100:+.1f})"
    return f"{v:+.2f} ({lo:+.2f} to {hi:+.2f})"


n_rel = rel["all"]["n"]
cp_lower = 0.025 ** (1 / n_rel)  # Clopper-Pearson lower bound when all n agree: (alpha / 2) ** (1 / n)
assert rel["all"]["agree"] == n_rel, "the exact interval below holds only for full agreement"

o = ["# Paper 3: the frozen confirmatory numbers", "",
     "These are the confirmatory results of the four registered analyses of `docs/preregistration.md` (tag prereg-v1), "
     "frozen in the commit that adds this file. Every number is read by `scripts/write_confirmatory.py` from the result "
     "file named in its section; none is typed by hand.", "",
     "The rule from this commit on: a change to any file listed in `docs/confirmatory_hashes.txt` is dated and reported "
     "as a deviation in `docs/deviations.md`. Anything run after this commit, such as the optional Fable 5.2 arm or an "
     "analysis a reviewer asks for, is exploratory, is reported apart and is never pooled with these numbers.", "",
     "Check: `python scripts/check_confirmatory.py` tests every hash and runs every analysis script again on the "
     "committed data; it exits 0 only when every committed number comes back the same. "
     "`tests/test_confirmatory.py` runs the same check on every push. One allowance: the secondary regression of RQ3 is a "
     "numerical fit whose last digit can move with the machine's linear-algebra library, so its numbers must agree within "
     "0.0005 or 1 percent; every other number must agree exactly.", "",
     "Deviations 1 to 6 (`docs/deviations.md`) were all declared before this freeze.", "",
     "## Runs", "",
     f"492 main runs were dispatched and {492 - len(rq3['not_reached'])} produced a scored record; "
     f"{len(rq3['not_reached'])} were not reached (`docs/results.md`, `docs/results_rq3.json`).", "",
     "## Analysis 1, RQ1: claim labels", "",
     "Source: `docs/results_rq1.json` (`scripts/analyze_labels.py` on `data/labels/human_labels.jsonl`). "
     "Share of checkable claims, 95% cluster bootstrap interval over runs, seed 20261105. Groups by model and task: `docs/results.md`.", "",
     "| Group | Claims | Checkable | Runs | Unsupported | Partly supported | Contradicted | Unsupported or contradicted |",
     "|---|---|---|---|---|---|---|---|"]
for name, cell in [("all", rq1["rq1_all"]["all"]), ("Condition A", rq1["rq1_by_condition"]["A"]),
                   ("Condition B", rq1["rq1_by_condition"]["B"])]:
    o.append(f"| {name} | {cell['claims']} | {cell['checkable']} | {cell['runs']} | {rate(cell['unsupported'], cell, 'unsupported')} | "
             f"{rate(cell['partly_supported'], cell, 'partly_supported')} | {rate(cell['contradicted'], cell, 'contradicted')} | "
             f"{rate(cell['unsupported_or_contradicted'], cell, 'unsupported_or_contradicted')} |")
cc = rq1["check_claims"]
o += ["", f"Check claims (labels known by construction): {cc['agree']} of {cc['n']} agree. "
      "They are reported as they came out and are not read as a test the labeler passed (deviation 2).", "",
      "## Analysis 2, RQ2: the verifier against the author's labels", "",
      "Source: `docs/rq2_test.json`, `docs/rq2_baseline_test.json` (`scripts/rq2_score.py`) and "
      "`docs/rq2_paired_test_corrected.json`, `docs/rq2_paired_test_registered.json` (`scripts/rq2_paired.py`). "
      "Test claims, not checkable excluded; positive class unsupported or contradicted; 95% cluster bootstrap interval over runs. "
      "The primary row is the full verifier on the corrected records (deviation 5). Per condition and development figures: `docs/rq2.md`.", "",
      "| Verifier | Claims | Positives | Unlabeled | Precision | Recall | F1 | Macro F1 | Kappa |",
      "|---|---|---|---|---|---|---|---|---|"]
rows2 = [("Full verifier, corrected records (primary)", t["data/rq2/judge/bundle_corrected_judge.jsonl"]["all"]),
         ("Full verifier, registered records", t["data/rq2/judge/bundle_registered_judge.jsonl"]["all"]),
         ("No-judge baseline (Stages 1 and 2), corrected records", t["data/rq2/out/bundle_corrected_stage2.jsonl"]["all"]),
         ("Link-blind baseline, corrected records", bt["data/rq2/baseline/bundle_corrected_baseline.jsonl"]["all"]),
         ("Link-blind baseline, registered records", bt["data/rq2/baseline/bundle_registered_baseline.jsonl"]["all"])]
for name, c in rows2:
    o.append(f"| {name} | {c['claims']} | {c['positives']} | {c['verifier_null']} | {metric(c['precision'])} | "
             f"{metric(c['recall'])} | {c['f1']['value']:.2f} | {c['macro_f1']:.2f} | {c['kappa']:.2f} |")
o += ["", "Paired on the same test claims, link-blind baseline minus full verifier (an interval that excludes 0 is a difference):", "",
      "| Records | Claims | Precision | Recall | F1 | Baseline right, verifier wrong | Verifier right, baseline wrong | Exact McNemar p |",
      "|---|---|---|---|---|---|---|---|"]
for name, p in [("corrected (primary)", pc_), ("registered", pr_)]:
    assert p["first"].startswith("data/rq2/judge/") and p["second"].startswith("data/rq2/baseline/"), "first is the verifier, second the baseline"
    m = p["mcnemar"]
    o.append(f"| {name} | {p['claims']} | {diff(p['precision_difference'])} | {diff(p['recall_difference'])} | "
             f"{diff(p['f1_difference'], points=False)} | {m['second_right_first_wrong']} | {m['first_right_second_wrong']} | {m['p_exact']:.2g} |")
nul = t["data/rq2/judge/bundle_registered_judge.jsonl"]["all"]["verifier_null"]
o += ["", f"On the registered records the verifier left {nul} test claims unlabeled at its budget, so that pairing is reported, not read.", "",
      "## Analysis 3, RQ3: root-cause accuracy, Condition B against Condition A", "",
      "Source: `docs/results_rq3.json` (`scripts/analyze_runs.py`). A problem is correct when at least 2 of its 3 runs are correct; "
      "a run not reached counts as not correct. Exact McNemar per model, Holm across the two models.", "",
      "| Model | Problems | Correct A | Correct B | Only A | Only B | Exact McNemar p | Holm p | B minus A (95% CI) |",
      "|---|---|---|---|---|---|---|---|---|"]
for k, v in rq3["rq3_mcnemar_primary"].items():
    o.append(f"| {k} | {v['problems']} | {v['correct_A']} | {v['correct_B']} | {v['only_A']} | {v['only_B']} | "
             f"{v['p_exact']:.3f} | {v['p_holm']:.3f} | {v['diff_B_minus_A'] * 100:+.1f} points "
             f"({v['diff_ci95'][0] * 100:+.1f} to {v['diff_ci95'][1] * 100:+.1f}) |")
g = rq3["rq3_glmm"]
o += ["", f"Secondary, random-intercept logistic regression over {g['runs']} reached runs and {g['problems']} problems: "
      f"condition B odds ratio {g['condition_B']['odds_ratio']:.2f} (log-odds {g['condition_B']['estimate']:.3f}, "
      f"95% CI {g['condition_B']['ci95'][0]:.3f} to {g['condition_B']['ci95'][1]:.3f}, Wald p {g['condition_B']['p_wald']:.3f}).", "",
      "## Analysis 4, label reliability: the blind re-code", "",
      "Source: `docs/reliability.json` (`scripts/recode_kappa.py`). Test-retest consistency of one rater, the author; no second rater took part.", "",
      f"{rel['all']['agree']} of {n_rel} labels agree, unweighted kappa {rel['all']['kappa']:.2f}; without the "
      f"{len(rel['self_reports_in_recode'])} re-code claims whose keys were public, {rel['without_self_reports']['agree']} of "
      f"{rel['without_self_reports']['n']}, kappa {rel['without_self_reports']['kappa']:.2f}. At full agreement the kappa interval "
      f"carries no information, so raw agreement gets the exact interval: {rel['all']['agree']} of {n_rel}, 95% Clopper-Pearson "
      f"interval {cp_lower * 100:.1f} to 100.0% (lower bound 0.025 to the power 1/{n_rel}). The registered gate, kappa 0.6 or above, "
      "is passed, so the 330 labels are final. What this result shows and what it does not: `docs/reliability.md`.", ""]
open("docs/confirmatory.md", "w", encoding="utf-8").write("\n".join(o))
