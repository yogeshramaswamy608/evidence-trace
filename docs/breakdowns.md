# Paper 3: descriptive breakdowns beside the frozen numbers

Written by `scripts/write_breakdowns.py` from committed files only; figures in `docs/breakdowns.json`. These breakdowns were planned in the manuscript's evaluation plan and are not among the four registered analyses, so they are descriptive and computed after the freeze of `docs/confirmatory.md`. No hashed file is changed.

## RQ1 by claim type

Share of checkable claims, 95% cluster bootstrap interval over runs, seed 20261105.

| Claim type | Claims | Checkable | Runs | Unsupported | Partly supported | Contradicted | Unsupported or contradicted |
|---|---|---|---|---|---|---|---|
| inference | 78 | 73 | 67 | 8.2% (2.7 to 14.5) | 38.4% (27.8 to 50.0) | 1.4% (0.0 to 4.3) | 9.6% (4.0 to 16.5) |
| observation | 199 | 199 | 150 | 5.0% (2.5 to 8.1) | 10.5% (6.5 to 15.1) | 6.0% (3.0 to 9.4) | 11.1% (6.9 to 15.8) |
| root_cause | 23 | 23 | 23 | 26.1% (8.7 to 43.5) | 43.5% (21.7 to 65.2) | 4.3% (0.0 to 13.0) | 30.4% (13.0 to 47.8) |

## RQ2 per agent model, test claims, corrected records

| Verifier | Agent model | Claims | Positives | Precision | Recall | F1 | Kappa |
|---|---|---|---|---|---|---|---|
| full_verifier_corrected | claude-haiku-5-5 | 88 | 11 | 15.5% (7.1 to 25.0) | 81.8% (55.6 to 100.0) | 0.26 | 0.11 |
| full_verifier_corrected | claude-sonnet-5-5 | 111 | 12 | 11.4% (4.5 to 19.2) | 66.7% (37.5 to 91.7) | 0.20 | 0.07 |
| link_blind_baseline_corrected | claude-haiku-5-5 | 88 | 11 | 23.8% (12.2 to 36.4) | 90.9% (70.0 to 100.0) | 0.38 | 0.30 |
| link_blind_baseline_corrected | claude-sonnet-5-5 | 111 | 12 | 18.2% (8.9 to 28.6) | 83.3% (58.3 to 100.0) | 0.30 | 0.22 |

## Judge cost, corrected records, 300 sampled claims

Thinking tokens are part of the output tokens. Seconds run from the first to the last logged reply of the pass.

| Pass | Calls | Input tokens | Output tokens | Thinking tokens | Cost (USD) | Calls per claim | Tokens per claim (in, out) | Seconds per claim | Seconds per call |
|---|---|---|---|---|---|---|---|---|---|
| full_verifier_corrected | 306 | 146,824 | 57,832 | 47,215 | 1.74 | 1.02 | 489.4, 192.8 | 3.04 | 2.99 |
| link_blind_baseline_corrected | 300 | 1,584,505 | 60,920 | 53,507 | 7.56 | 1.0 | 5,281.7, 203.1 | 3.18 | 3.19 |
