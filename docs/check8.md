# Deviation 8: two records against fifty (exploratory)

Declared in `docs/deviations.md` before the run. One run: Actions run 47982669546 on Dec 8, 2026 (UTC; Dec 7, 2026 Pacific), at commit 87324c9 (`data/rq2/check8/verifier_commit.txt`). The frozen Stage 3 judge (Claude Opus 5.5, the frozen prompt, output limit 4,096 tokens) read each of the 174 Condition A test claims with the first two items of the baseline's ranking: 174 calls, 0 errors, every reply ending on its own (`end_turn`), 86,621 input and 32,918 output tokens, 1.00 USD at list prices. The 50-item arm is the stored link-blind baseline run (`data/rq2/baseline/bundle_corrected_baseline.jsonl`), unchanged.

Scored once by `scripts/rq2_score.py` on the 173 checkable claims (`docs/check8_test.json`): 21 positives (unsupported or contradicted), 95% cluster bootstrap intervals over 126 runs.

| Arm | Flagged | Caught | Precision | Recall | F1 | Kappa |
|---|---|---|---|---|---|---|
| First two ranked records | 104 | 17 of 21 | 16.3% (10.1 to 24.0) | 81.0% (63.2 to 96.0) | 0.27 (0.17 to 0.38) | 0.16 |
| Up to 50 ranked records | 89 | 19 of 21 | 21.3% (14.0 to 29.6) | 90.5% (76.5 to 100) | 0.35 (0.24 to 0.45) | 0.24 |

Paired, fifty minus two: precision +5.0 points (1.9 to 8.8), recall +9.5 points (0.0 to 26.1), F1 +0.07 (0.03 to 0.13). On the four labels, only the fifty-item arm was right on 34 claims and only the two-record arm on 15 (exact McNemar p = 0.0094).

Of the 119 claims the author labeled supported, the two-record arm called 65 unsupported and the fifty-item arm 53. The frozen results do not change.
