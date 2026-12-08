# Paper 3: the frozen confirmatory numbers

These are the confirmatory results of the four registered analyses of `docs/preregistration.md` (tag prereg-v1), frozen in the commit that adds this file. Every number is read by `scripts/write_confirmatory.py` from the result file named in its section; none is typed by hand.

The rule from this commit on: a change to any file listed in `docs/confirmatory_hashes.txt` is dated and reported as a deviation in `docs/deviations.md`. Anything run after this commit, such as the optional Fable 5.2 arm or an analysis a reviewer asks for, is exploratory, is reported apart and is never pooled with these numbers.

Check: `python scripts/check_confirmatory.py` tests every hash and runs every analysis script again on the committed data; it exits 0 only when every committed number comes back the same. `tests/test_confirmatory.py` runs the same check on every push. One allowance: the secondary regression of RQ3 is a numerical fit whose last digit can move with the machine's linear-algebra library, so its numbers must agree within 0.0005 or 1 percent; every other number must agree exactly.

Deviations 1 to 6 (`docs/deviations.md`) were all declared before this freeze. Deviation 7 and the note of Dec 7, 2026 were added after it; neither changes a result file or a number in it.

## Runs

492 main runs were dispatched and 488 produced a scored record; 4 were not reached (`docs/results.md`, `docs/results_rq3.json`).

## Analysis 1, RQ1: claim labels

Source: `docs/results_rq1.json` (`scripts/analyze_labels.py` on `data/labels/human_labels.jsonl`). Share of checkable claims, 95% cluster bootstrap interval over runs, seed 20261105. Groups by model and task: `docs/results.md`.

| Group | Claims | Checkable | Runs | Unsupported | Partly supported | Contradicted | Unsupported or contradicted |
|---|---|---|---|---|---|---|---|
| all | 300 | 295 | 191 | 7.5% (4.8 to 10.5) | 20.0% (15.4 to 24.8) | 4.7% (2.4 to 7.4) | 12.2% (8.6 to 15.9) |
| Condition A | 266 | 261 | 160 | 8.4% (5.4 to 11.8) | 17.6% (13.3 to 22.3) | 4.6% (2.2 to 7.3) | 13.0% (9.3 to 17.2) |
| Condition B | 34 | 34 | 31 | 0.0% (0.0 to 0.0) | 38.2% (23.5 to 54.5) | 5.9% (0.0 to 15.2) | 5.9% (0.0 to 15.2) |

Check claims (labels known by construction): 22 of 30 agree. They are reported as they came out and are not read as a test the labeler passed (deviation 2).

## Analysis 2, RQ2: the verifier against the author's labels

Source: `docs/rq2_test.json`, `docs/rq2_baseline_test.json` (`scripts/rq2_score.py`) and `docs/rq2_paired_test_corrected.json`, `docs/rq2_paired_test_registered.json` (`scripts/rq2_paired.py`). Test claims, not checkable excluded; positive class unsupported or contradicted; 95% cluster bootstrap interval over runs. The primary row is the full verifier on the corrected records (deviation 5). Per condition and development figures: `docs/rq2.md`.

| Verifier | Claims | Positives | Unlabeled | Precision | Recall | F1 | Macro F1 | Kappa |
|---|---|---|---|---|---|---|---|---|
| Full verifier, corrected records (primary) | 199 | 23 | 0 | 13.3% (7.8 to 19.1) | 73.9% (55.0 to 90.9) | 0.23 | 0.23 | 0.09 |
| Full verifier, registered records | 199 | 23 | 60 | 14.3% (7.3 to 21.8) | 52.2% (30.8 to 73.7) | 0.22 | 0.24 | 0.09 |
| No-judge baseline (Stages 1 and 2), corrected records | 199 | 23 | 0 | 16.7% (0.0 to 66.7) | 4.3% (0.0 to 14.3) | 0.07 | 0.25 | 0.04 |
| Link-blind baseline, corrected records | 199 | 23 | 0 | 20.6% (13.3 to 28.4) | 87.0% (71.4 to 100.0) | 0.33 | 0.43 | 0.26 |
| Link-blind baseline, registered records | 199 | 23 | 0 | 17.3% (10.7 to 24.4) | 73.9% (55.0 to 90.9) | 0.28 | 0.41 | 0.23 |

Paired on the same test claims, link-blind baseline minus full verifier (an interval that excludes 0 is a difference):

| Records | Claims | Precision | Recall | F1 | Baseline right, verifier wrong | Verifier right, baseline wrong | Exact McNemar p |
|---|---|---|---|---|---|---|---|
| corrected (primary) | 199 | +7.3 points (+3.9 to +11.7) | +13.0 points (+0.0 to +27.8) | +0.11 (+0.06 to +0.17) | 54 | 17 | 1.3e-05 |
| registered | 199 | +3.1 points (-3.2 to +9.2) | +21.7 points (-4.5 to +46.2) | +0.06 (-0.04 to +0.15) | 35 | 39 | 0.73 |

On the registered records the verifier left 60 test claims unlabeled at its budget, so that pairing is reported, not read.

## Analysis 3, RQ3: root-cause accuracy, Condition B against Condition A

Source: `docs/results_rq3.json` (`scripts/analyze_runs.py`). A problem is correct when at least 2 of its 3 runs are correct; a run not reached counts as not correct. Exact McNemar per model, Holm across the two models.

| Model | Problems | Correct A | Correct B | Only A | Only B | Exact McNemar p | Holm p | B minus A (95% CI) |
|---|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | 41 | 20 | 18 | 2 | 0 | 0.500 | 1.000 | -4.9 points (-12.2 to +0.0) |
| claude-sonnet-5-5 | 41 | 26 | 28 | 0 | 2 | 0.500 | 1.000 | +4.9 points (+0.0 to +12.2) |

Secondary, random-intercept logistic regression over 488 reached runs and 41 problems: condition B odds ratio 0.70 (log-odds -0.353, 95% CI -1.030 to 0.323, Wald p 0.306).

## Analysis 4, label reliability: the blind re-code

Source: `docs/reliability.json` (`scripts/recode_kappa.py`). Test-retest consistency of one rater, the author; no second rater took part.

60 of 60 labels agree, unweighted kappa 1.00; without the 6 re-code claims whose keys were public, 54 of 54, kappa 1.00. At full agreement the kappa interval carries no information, so raw agreement gets the exact interval: 60 of 60, 95% Clopper-Pearson interval 94.0 to 100.0% (lower bound 0.025 to the power 1/60). The registered gate, kappa 0.6 or above, is passed, so the 330 labels are final. What this result shows and what it does not: `docs/reliability.md`.
