# Label reliability: the blind re-code

Registered check (preregistration, item 4): the author re-coded 60 claims, drawn at random (seed `20261105:recode`), with his first labels hidden, on the same rubric (version 1). Unweighted kappa below 0.6 would have meant one rubric revision and a full relabel.

The re-code was saved Nov 29, 2026, 18.49 to 19.18 days after each claim's first label. A saved time is an entry time, not a decision time: the author drafted in private notes and pasted. The page keeps the last save of each entry only; 8 entries were saved more than once (`saved_more_than_once`), so whether a label changed between saves is not recorded.

Result (`scripts/recode_kappa.py`, figures in `docs/reliability.json`): 60 of 60 labels agree, kappa 1.0. Without the 6 re-code claims whose keys were public from Nov 11, 2026 (the 19 self-report keys, deviation P5 b): 54 of 54, kappa 1.0. The bootstrap interval is 1.0 to 1.0 and carries no information at full agreement.

What this shows and what it does not: the author applies his own rubric the same way twice. It does not show that another person would agree. 40 of the 60 claims carry the label supported, and contradicted and not checkable appear once each, so the rare labels are barely tested. The author may remember some claims after about 18 days. No second rater took part.

Evidence ids: 7 re-code entries record "Unconfirmed for this run" in place of ids (`evidence_ids_unconfirmed`), so agreement is reported on labels only.

Files, published after the re-code as registered: `data/labels/human_labels.jsonl` (the 330 first labels, sha256 6648a243..., the fingerprint cited in `docs/results.md`), `data/labels/label_records.jsonl` (the same labels with evidence ids and reasons), `data/labels/recode.jsonl` and `data/labels/recode_key.json` (the 60 re-code answers and their map to first labels), `data/labels/self_report_keys.json` (the 19 self-report keys).
