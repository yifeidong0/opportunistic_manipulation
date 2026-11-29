# Phase 3.11b handoff — play-data scaling ablation of the world model

Updated: 2026-11-23 12:31 CET. **Phase 3.11b is CLOSED (all runs FINAL, page published).** Read REPORT_311b.md (Chinese report) or RESULTS_311b.md
(English, tables), then PLAN_311b.md (registered design) and RUN_LOG_311b.md (ledger).

## State
- Nothing running (all bdex units stopped by themselves; GPU idle). Seven world models in results/phase_3_11b/models/l1_x* (×100 = l1_38b_all);
  closed-loop records results/phase_3_11b/eval/ours_x*/ (160 each); tables / figure: `python3 scripts/v311b/anal311b.py`.
- Findings: offline accuracy improves monotonically with diminishing returns (support-change median 108.6° → 48.5° at ×1 → 37.8° at ×100);
  closed loop flat from ×0.1 to ×100 (56.5–60.3 %), only ×0.01 worse (51.5 %, 28 lost; vs registered 66 vs 84, p = 0.004).
  Registered H3 contrasts ×10 vs ×1 (77 vs 77) and ×100 vs ×10 (80 vs 78), Holm 1.0 → not supported.
- Caveat (coverage audit 11:58): 34 of 37 panel objects are in the play pool; subset.json "objects" = vocabulary, not coverage (×0.01 covers 16).
- Page (private, new): https://claude.ai/artifact/QZvKFCs21NZbJiwZcfypLD v1 — built by scripts/v311b/site311b.py; videos copied to interesting_results/311b/ (README).
- No commits (Phase 3.11 rule); all files are on disk.

## Resume after power loss (outputs on disk are never recomputed)
1. `scripts/guard/launch.sh g311b_chain 12G --env opman_gpu -- bash scripts/v311b/chain311b.sh` (skips trained models; a model interrupted
   mid-training resumes from its last 500-step checkpoint; re-appends jobs idempotently; restarts both queues if inactive).
2. Closed-loop jobs that were running at the loss are marked done in jobs/q311b_eval.txt.done although their scenes may be missing: run
   `python3 scripts/v311b/anal311b.py` to see records per arm, then append a resume list, e.g. `sed 's/^p311b_/p311b_r1_/' jobs/q311b_eval.txt | grep -v '^#' >> jobs/q311b_eval.txt`
   (the evaluator skips existing scene records, so finished scenes cost nothing).

## Next (proposed, not started)
1. Evaluation on objects absent from the play pool (this panel has only 3), comparing ×0.1 / ×1 / ×100 — tests whether data quantity matters for new objects.
2. Kind vs amount: same tick count from the archive vs from Phase 3.11 in-scene play (×1 scale, ≈ 70 k ticks).
3. Tipping-direction bimodality: change the model output (multimodal / direction-conditioned) rather than adding data.
