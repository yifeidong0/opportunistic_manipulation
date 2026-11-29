# Phase 5.7 handoff

Updated: 2026-11-27 14:46 CET. **Phase 5.7 is closed (13:39).** Read REPORT_57.md first (answers, tables, limitations, next experiments); all tables in RESULTS_57.md (`python3 scripts/v57/res57.py`); decisions H1–H15 in DECISIONS_57.md; chronology RUN_LOG_57.md. Nothing is committed (user rule). No unit is running.

## Final state

- Minimal recipe (Dev55, then fresh Conf57 run once): teacher-visited data + a small MLP ensemble (0.35 M) or the DiT + the Ours 5.6 controller without hinge cost. Conf57: reference 55/72; no hinge 54; teacher-only 55; 0.35 M MLP 57; DiT 59 (p 0.45). Losses rise by 1–2 with less data or capacity.
- Fresh 144 (Conf56 + Conf56b): Phase 5.5 80, Phase 5.5b 69, Ours 5.6 111, privileged 133.
- Other combinations (rail fixed): privileged 21 / 21 / 21 / 22 / 18 of 24 on a–e, 24/24 on f; 16 of 17 failures are face-change goals.
- Cross-category, same 120 trials (a–e; equal data 12 994 per combination): per-combination MLPs 84, joint MLP J5 83, J5 + geometry vector 83, joint DiT DIT_J5 92 (11 lost vs 6), block-trained C_all without new data 74 (13 lost), privileged 103. f (block + Phillips) is C_all's training configuration and held out for the cross-category models: J5 19/24, DIT_J5 19/24.
- Videos: interesting_results/56 (fresh144_1x / _2x) and interesting_results/57 (cmp_repose, cmp_reorient, data_composition, wm_accuracy, geo_overview, geo_J5, geo_DIT_J5 + panels).
- Pages (private, published 14:36-14:46 on user request): Phase 5.6 https://claude.ai/artifact/Nwv7VpphU1vWP3Np7VD1gb (scripts/v56/site56.py), Phase 5.7 https://claude.ai/artifact/P3scjEdmbkrbs44be5vzUj (scripts/v57/site57.py; P56_URL=https://claude.ai/artifact/Nwv7VpphU1vWP3Np7VD1gb python3 scripts/v57/site57.py). Rebuild + republish the same file paths to update.

## Next (REPORT_57 §8, not started)

1. Paper: the outcome model's inputs carry no explicit geometry (paper/main.tex says they do); J5g = J5 shows an explicit geometry vector is not needed.
2. DiT loss head on new combinations (predicted p(loss) vs simulated losses on the validation roots; DiT poses + MLP loss head on the same 120 trials); second seeds for J5, per-combination models and DIT_J5.
3. (done 14:45: geo_J5.mp4 / geo_DIT_J5.mp4, same format as geo_overview, not same trials) A same-trial J5 / DIT_J5 / privileged comparison video is still open.

## Post-reboot step (done 13:38)

Reboot 12:47; CUDA verified; postreboot57.sh trained DIT_J5 (GPU, 819 s) and ran its closed loop (geoevalq57d.sh, 144/144 by 13:38); evalditgeo57.py wrote models/geo/DIT_J5/metrics.json. Do NOT run resume57.sh or postreboot57.sh again: every driver has finished (both are stateless and would only skip finished work).

## After a restart or power loss (one command)

1. `bash scripts/guard/launch.sh p57_crashcheck 3G --env opman --wait -- python scripts/v55b/crashcheck55b.py --apply --since "YYYY-MM-DD HH:MM" $(ls -d results/phase_5_7/eval/*/*/* results/phase_5_7/eval/geo/*/*/* results/phase_5_7/data/geo/*/*/* results/phase_5_6/eval/conf*/*/* 2>/dev/null)`
2. `bash scripts/v57/resume57.sh` restarts every stateless driver whose log lacks its completion line: Dev55 driver (devq57.sh, MAXU=8), Phase 5.6 comparison drivers (confq56.sh / confq56b.sh, MAXU=4), Conf57 driver (confq57.sh, MAXU=8), cross-category collection (collectq57.sh, 8 workers, target 15 000 per combination). Workers skip finished trials; the collection stop rule re-counts records on disk (count57.py).

Load policy (DECISIONS H5, H8): at most 16 closed-loop units in total (8 collection + 8 evaluation), launches staggered, bdex.slice anonymous memory < 11 GB before every launch, at most one render or training job besides them.
