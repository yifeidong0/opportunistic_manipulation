# Phase 3.1 handoff

Updated 2026-11-08 01:12 CET (t0 00:19, deadline 12:19 CET, 2026-11-08). **Status: PLAY RUNNING (9 runs, queue bdex-q31_play3, 17k ticks each); W31 training is armed to start automatically when play completes (unit bdex-p31_after_play, script results/phase_3_1/logs/after_play.sh); grasp bank and benchmark manifest frozen; evaluator, renderer and report builder tested.** Branch nov_5_contact_graph_2_13.

## Artifacts so far
- Physical module: `src/opportunistic_play/envs/physical_tool.py` (env `OPlayPhysTool-v0`, acquisition, contacts, frozen drive, PhysicalToolGeometry); integrity smoke `scripts/v31/smoke31.py`, video `results/phase_3_1/smoke/040_large_marker_transverse_0.030_0.00_physical.mp4`.
- Grasp synthesis: `src/opportunistic_play/grasps31/{geometry,proposals}.py`, prior `src/opportunistic_play/configs/phase31_physical_grasps.yaml`, screening `scripts/v31/grasps31_screen.py` → `results/phase_3_1/grasps/<tool>/cand_*.json`, bank `scripts/v31/grasps31_bank.py` → `GRASP_SPLIT_31.json` (frozen, copied to docs).
- Play: `scripts/v31/play31.py` → `results/phase_3_1/play/<tool>/<object>/train/` (index.json, rec_*.json, sc_*.npz with tool arrays).
- World model: `src/opportunistic_play/models/wm31.py`, trainer `scripts/v31/train31.py` → `results/phase_3_1/wm/w31`.
- Evaluation: `scripts/v31/eval31.py` (paired physical / frozen), controllers `CONTROLLERS_31.json`, manifest `MANIFEST_31.json` (432 per condition), job lists `scripts/v31/jobs31.py` → `jobs/p31_eval_*.txt`.
- Videos: `scripts/v31/video31.py` (physical replay; styles slim / slimforce; spec format of video210b). Report: `scripts/v31/page31.py` → `RESULTS_31.md`.

## Resume commands
1. Play: `rm -f jobs/p31_play.txt.done; scripts/guard/launch.sh q31_play 1G -- python scripts/guard/queue.py jobs/p31_play.txt --parallel 9 --global-prefix p31p --min-free-gb 8` (runs resume from their index.json).
2. World model: `scripts/guard/launch.sh p31_wm 12G --env opman_gpu -- bash results/phase_3_1/logs/after_play.sh` (waits for play, builds the wmdata view, trains; resumable from checkpoints).
3. Main matrix: `python3 scripts/v31/jobs31.py --ctrl w31` then `scripts/guard/launch.sh q31_eval 1G -- python scripts/guard/queue.py jobs/p31_eval_w31.txt --parallel 14 --global-prefix p31e_w31_g --min-free-gb 8`; controls: `--ctrl w31_frozenrel --subset aux --attachments physical`, `--ctrl w31_random --subset aux --attachments physical`.
4. Report: `python3 scripts/v31/page31.py "<status>"`.

## Not done yet
Play completion; W31 training and held-out metrics; main matrix (both attachments) and controls; same-tool grasp comparison video; two ≥ 20-min 3×3 mosaics (physical, frozen) with manifests; attachment_ablation_sr.csv; grasp atlas PNG; interesting_results/31; final report, failures, memory note.
