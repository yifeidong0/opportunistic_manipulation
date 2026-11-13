# Phase 3.8 — Handoff (read first after a context loss or model switch)

Updated: 2026-11-13 19:07 CET. Status: **pre-registered program closed (Gates A pass on count, B fail for L2, C fail, D not run); user amendments H7 (hybrid controller, promoted to ours38) and H8 (fixture-leaning play F → wm38b → ours38b) in their final evaluations; Gate B audit (tick-model split) running.**

## State (17:55, ≈ 16.2 h active of the ≥ 20 h program; started 2026-11-12 21:15)
- Read REPORT_38.md §1 (answers 1–9), then RESULTS_38.md §5.9 (frozen-model control, 360 dev), §5.10–5.10c (hybrid, promoted), §3d / §4.8 / §5.11 (fixture-leaning play F and wm38b), §4.9 (Gate B audit).
- Promoted controller: **hyb38 = ours38** (CONTROLLERS_38.json `_meta.promoted_ours38`): 231 / 360 dev vs ours36 243 (p 0.096), old hierarchy ours38_r5 214 (p 0.021), flat38_r5 210 (p 0.014).
- Locked two thirds (LOCKED38, 673) untouched; no untouched-test claim exists. Development third is instance-seen after Ep / Ep2 / Fd.

## Running (all through scripts/guard; check with `systemctl --user list-units 'bdex-*'`)
- q38_dev_38bs2 (relaunched 19:06 with 10 workers): ours38b_s (hybrid + wm38b) and ours38b_all_s (hybrid + wm38b-all), strict gate, all 360 dev trials, prefix ids first (jobs/p38_dev_38b_s.txt, 240 jobs, 8 workers). Then: `cmp38 --set dev --a hyb38 --b ours38b_s` (and _all_s, and vs ours36 / ours38_r5) → RESULTS §5.11b, REPORT answer for H8.
- p38_l1ho: tick model with the root-level hold-out (scripts/v38/l1_ho.sh; GPU training then CPU imagination ≈ 1.5 h) → RESULTS §4.9 corrected L1-vs-L2 table, REPORT answers 5 / Gate B verdict.
- DONE 19:04: cmp38hyb, mos38hyb, ov38hyb rendered, QA'd, copied to interesting_results/308 (README updated).
- (done) q38_vidhyb: 36-row same-trial video ours36 / ours38_r5 / hyb38 (jobs/p36v_cmp38hyb.txt, 1 worker; concat with results/phase_3_8/videos/cmp38hyb/compare_concat.sh when 36 parts exist).
- q38_mos: 3 × 3 mosaic of hyb38 (scripts/v38/plans38.py mosaic hyb38 mos38hyb; 81 distinct episodes, 6 successes + 3 failures per panel, panels 7–9 test-split but played, labelled not unseen; jobs/p36v_mos38hyb.txt, 1 worker). Stack with `VD=results/phase_3_8/videos/mos38hyb bash scripts/v36/stack36.sh` when 81 parts exist.
- Page builder rewritten 18:00 (scripts/v38/site38.py: in-order sections, key table from records, mosaic + cmp38hyb slots). Builds at ≈ 149 MB assets before the two new videos; check the 256 MB limit after adding them (drop a documentary or the grid JPEGs first, say so on the page).

## Resume (every command skips finished outputs; delete the matching jobs/*.done before relaunching a queue)
```
scripts/guard/launch.sh q38_dev_38bs2 1G -- python scripts/guard/queue.py jobs/p38_dev_38b_s.txt --parallel 10 --min-free-gb 14
scripts/guard/launch.sh p38_l1ho 10G -- bash scripts/v38/l1_ho.sh
scripts/guard/launch.sh q38_vidhyb 1G -- python scripts/guard/queue.py jobs/p36v_cmp38hyb.txt --parallel 1 --min-free-gb 14
scripts/guard/launch.sh q38_mos 1G -- python scripts/guard/queue.py jobs/p36v_mos38hyb.txt --parallel 1 --min-free-gb 14
bash results/phase_3_8/videos/cmp38hyb/compare_concat.sh
python scripts/v38/cmp38.py --set dev --a hyb38 --b ours38b_s --json results/phase_3_8/analysis/cmp_hyb38_ours38b_s_dev360.json
python scripts/v38/failures38.py; python scripts/v38/site38.py
```
(eval jobs regenerate with the inline generator in the 17:48 RUN_LOG entry or `python scripts/v38/jobs38.py --set dev --ctrls ours38b_s ours38b_all_s --chunk 3`.)

## Remaining after these
1. RESULTS §4.9 / §5.11b, REPORT answers (5, 6, H7, H8) and §3 closure; FAILURES (failures38.py).
2. Page: add hybrid + wm38b sections and the cmp38hyb video to scripts/v38/site38.py; build; publish (≤ 256 MB per version; 64 MB batches) only when no bdex unit runs; README in interesting_results/308 with the URL; copy cmp38hyb to interesting_results/308/videos.
3. Memory phase38-stage.md; commit.
