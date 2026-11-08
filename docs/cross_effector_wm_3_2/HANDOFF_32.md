# Phase 3.2 handoff

Page: https://claude.ai/artifact/8NyTxdxm7C8KKV5gpVCEvk (builder scripts/v32/site32.py; publish results/phase_3_2/artifact/page.html with files.json).

Updated 2026-11-08 18:55 CET (t0 09:10; estimated end ≈ 21:00-21:30 CET). **Status: MATRIX FINAL (17:32). Random control final; constant-relative control running (queue q32_ctrl). Panel renders running (queue q32_vid2, jobs/p32_videos2.txt); chain unit c32_after_panels then stacks the mosaics (scripts/v32/stack32.sh). Affordance video and W32 clip done. Then: qa32, copies to interesting_results/302, site32 + publish. Resume renders: re-queue jobs/p32_videos2.txt (existing slot parts are skipped), then bash scripts/v32/stack32.sh.** Branch nov_5_contact_graph_2_13. Read PLAN_32.md, then RUN_LOG_32.md.

## Pipeline and resume commands (all through scripts/guard; outputs are atomic per record and resumable)
1. Screening: `scripts/guard/launch.sh q32_grasps 1G -- python scripts/guard/queue.py jobs/p32_grasps.txt --parallel 18 --global-prefix p32g --min-free-gb 6` (skips finished candidates).
2. Bank + split: `python3 scripts/v32/grasps32_bank.py` -> docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json. Fixture pools: `python scripts/v32/fixtures32.py`. Manifest: `python scripts/v32/manifest32.py`.
3. Grasp-synthesis figures: `scripts/v32/atlas32.py --tool <id>` per included tool -> results/phase_3_2/figures/.
4. Play: `python3 scripts/v32/playjobs32.py` then `scripts/guard/launch.sh q32_play 1G -- python scripts/guard/queue.py jobs/p32_play.txt --parallel 18 --global-prefix p32p --min-free-gb 6` (runs resume from index.json).
5. W32: wmdata links + `scripts/v31/train31.py --roots results/phase_3_2/wmdata --out results/phase_3_2/wm/w32` (GPU env opman_gpu; tool tables cached first in the simulator env).
6. Matrix: `python3 scripts/v32/jobs32.py --ctrl w32` then queue jobs/p32_eval_w32.txt; controls `--ctrl w32_random --subset aux --attachments physical`, same for w32_frozenrel.
