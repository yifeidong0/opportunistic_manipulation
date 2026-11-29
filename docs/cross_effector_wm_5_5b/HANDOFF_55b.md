# Phase 5.5b handoff

Updated: 2026-11-26 23:58 CET. Read REPORT_55b.md first, then RESULTS_55b.md (generated: `python3 scripts/v55b/res55b.py`), METHOD_55b.md, PLAN_55b.md, PLAN_55b_DATA.md, DECISIONS_55b.md, RUN_LOG_55b.md. Nothing is committed (user rule).

## After a restart or power loss (one command)

1. Integrity check, then quarantine broken / unfinished trials (DECISIONS E19; set --since to ~30 min before the crash):
   `DIRS=$(ls -d results/phase_5_5b/data/{edge,edge_val}/*/E_* results/phase_5_5b/data/{refine,refine_val}/repose/E_refine results/phase_5_5b/eval/panel/repose/PL_* results/phase_5_5/eval/dev55/*/PC_face_flip); bash scripts/guard/launch.sh p55b_crashcheck 3G --env opman --wait -- python scripts/v55b/crashcheck55b.py --apply --since "YYYY-MM-DD HH:MM" $DIRS`
   (add results/phase_5_5b/models/grid cells and the dev55 tags of any newer closed-loop arm once they exist)
2. `bash scripts/v55b/resume55b.sh` — relaunches everything still needed (after collection stopped it launches only p55b_sweepcl = scripts/v55b/sweepcl55b.sh: closed loop, table, then the GPU grid lanes; E22; and, until results/logs/p55b_ctlq.log shows CTLQ55B_DONE, p55b_ctlq = scripts/v55b/ctlwait55b.sh → ctlq55b.sh for the E23 controls): flip-seek collection while results/phase_5_5b/analysis/collect_stop.json is absent, and the sweep pipeline p55b_sweep (scripts/v55b/sweep55b.sh: count-based stop → caches → sweep cells → closed loop → analysis/sweep20k.md). Running units are left alone; finished work is skipped from disk. After a crash also add results/phase_5_5/eval/dev55/*/S20_* and results/phase_5_5b/eval/panel/repose/PL_S20_* / PL_pc_face_flip to the integrity-check dirs.

## State (23:58) — phase complete; page published

- Part 1 (diagnosis) complete: two error sources (face changes the model cannot anticipate; train / planning input mismatch). Oracle landing face 42/72 vs PC_face 31/72 on Dev55 (REPORT_55b Sections 0–5).
- Part 2 (training-data composition) complete (REPORT_55b Section 5b; RESULTS_55b Sections 9–11; analysis/sweep20k.md, analysis/ctl55b.md):
  - N = 20 000 face-share sweep (0 / 3 / 10 / 25 / 50 %): face-change AP 0.07 → 0.26–0.28 plateau; Dev55 23 / 27 / 25 / 24 / 31 of 72, no trend, all below PC_face_flip 36/72.
  - Controls (E23): deficit = training size (S20p_f25 26/72 with a planning-distribution remainder; C_plan_u 36/72 with uniform batches; retrain difference 2). All data (C_all, 90 206): best offline (AP 0.39), Dev55 37/72 (level), placement panel 21/48 vs 7/48 (p = 0.003; panel shares the refinement-state start sampler).
  - N = 10 000 grid: chosen cell f25_g30 28/72, panel 14/48.
- Power losses 14:56 and ~17:08 and the 22:32 systemd-oomd kill (also killed the user's Chrome) are documented in RUN_LOG / DECISIONS E18–E22. No jobs are running after the videos.
- Results page: https://claude.ai/artifact/Tcy32oBdozr5yWFFRJfFgJ (version 2, 23:56; private). Videos and key figures copied to interesting_results/55b (README lists each file and source).
- Recommended next steps (REPORT Section 6): keep all collected data (C_all) as the default training set; attack face-change prediction directly (soft labels from nudged re-simulation, physical tipping features, a dedicated classifier judged by closed-loop recovery towards the 42/72 oracle); second seed of C_all before any sealed-panel use (user decision).

## Resume commands (each resumable; finished trials / models are skipped)

All jobs go through the guard: `bash scripts/guard/launch.sh <name> <mem> [--env opman] -- <command>`.

- Closed loop, planning-consistent models: `for m in face term; do for t in reorient reposition repose; do bash scripts/guard/launch.sh p55b_dev_${m}_$t 5G -- bash scripts/v55b/q55b.sh $t 200 223 12 -- --arm wm --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/pc_$m --tag PC_$m --log --out results/phase_5_5/eval/dev55; done; done` (prior-corrected: `--model pc55b:results/phase_5_5b/models/pc_face:0.103 --tag PC_face_cal`)
- Oracle mode (privileged): `for t in reorient reposition repose; do for lo in 200 212; do bash scripts/guard/launch.sh p55b_om_${t}_$lo 5G --env opman -- bash scripts/v55b/q55o.sh $t $lo $((lo+11)) 4 -- --arm wm --rank-all --oracle mode --pool full --max-decisions 24 --model pc55b:results/phase_5_5b/models/pc_face --tag OM_face --log --out results/phase_5_5/eval/dev55; done; done` (extra descending workers: scripts/v55b/omrev55b.sh <task> <roots...>)
- Tabulate: `bash scripts/guard/launch.sh p55b_tab 2G --env opman --wait -- python scripts/v55/tab55.py --panel results/phase_5_5/eval/dev55 --tags Full54 Bcomb2_all Bfinal PC_term PC_face PC_face_cal OM_face T1a --pairs PC_term:Bcomb2_all PC_face:Bcomb2_all PC_face_cal:Bcomb2_all PC_face_cal:PC_face PC_term:Full54 PC_face:Full54 PC_face:PC_term OM_face:PC_face OM_face:Bcomb2_all --out results/phase_5_5b/analysis/dev55_55b`
- Flip data: `bash scripts/guard/launch.sh p55b_flip_<task>_<lo> 4G -- bash scripts/v55b/flipdata55b.sh <task> <lo> <hi>` (task reorient / repose; ranges 1501–1549, 1551–1599, 1601–1649)
- Retrain with flip data: `OPLAY_DEVICE=cpu python scripts/v55b/pc55b.py --head face --train-extra results/phase_5_5b/data/flip --cache results/phase_5_5b/data/pc_cache_flip.pt --out results/phase_5_5b/models/pc_face_flip` (GPU in env opman_gpu only when the chassis is cool), then `python scripts/v55b/pcan55b.py --model results/phase_5_5b/models/pc_face_flip --out results/phase_5_5b/analysis/pcan_pc_face_flip`
- Learning curve: `bash scripts/guard/launch.sh p55b_curve 6G --env opman -- bash scripts/v55b/curve55b.sh`
- Offline analyses: wmdiag55b.py + diagan55b.py (matched candidates), predict55b.py --worker k --workers 6 (predictability), ceiling55b.py, obs55b.py, pcan55b.py, pcloss55b.py, flipclf55b.py (all in scripts/v55b; outputs in results/phase_5_5b/analysis)
- Videos: `bifvid55b.py --out results/phase_5_5b/videos/bif` then `bash scripts/v55b/bifrender55b.sh`; `predvid55b.py --out results/phase_5_5b/videos/pred` then `bash scripts/v55b/predrender55b.sh`; same-trial grids: `python scripts/v55b/vid55b.py spec --panel results/phase_5_5/eval/dev55/<task> --arms Bcomb2_all PC_face OM_face T1a --order-arm OM_face --max-roots 6 --out results/phase_5_5b/videos/spec_<task>` then `vid55b.py grid --spec results/phase_5_5b/videos/spec_<task>_same.json --out results/phase_5_5b/videos/same_trials_<task>.mp4` (env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src)
- Data composition: starts `python scripts/v55b/mkstarts55b.py --family <tedge|redge|junc|refine> --ids <lo-hi> --out results/phase_5_5b/data/starts`; collection worker `bash scripts/v55b/genteach55b.sh <family> <lo> <hi> <max decisions> <flipseek|refineseek> results/phase_5_5b/data/starts <out dir>` (train out: data/edge, data/refine; held-out: data/edge_val, data/refine_val, ids 5000100–5000139); grid `bash scripts/v55b/gridq55b.sh` (cells → results/phase_5_5b/models/grid/f??_g??); placement panel `bash scripts/v55b/panelq55b.sh <tag> <k> <K> -- --arm wm --model <spec>`.
- Documents and page: `python3 scripts/v55b/res55b.py; python3 scripts/v55b/figs55b.py; python3 scripts/v55b/site55b.py`

## Key paths

scripts/v55b (pc55b, mpc55b, mpc55o = oracle-mode copy of scripts/v55/mpc55x.py, q55b.sh, q55o.sh, omrev55b.sh, flipdata55b.sh, curve55b.sh, analyses, videos, res55b, figs55b, site55b), results/phase_5_5b/{analysis, models, data, videos, figures, artifact}; closed-loop trials in results/phase_5_5/eval/dev55/<task>/<tag>.
