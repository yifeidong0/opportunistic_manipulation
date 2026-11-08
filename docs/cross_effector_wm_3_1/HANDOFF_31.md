# Phase 3.1 handoff

Updated 2026-11-08 02:58 CET (t0 00:19, deadline 12:19 CET, 2026-11-08). **Status: MAIN MATRIX 329/432 physical records (queue bdex-q31_eval, finishes ~03:20); random control complete; same-tool MPC + videos done; frozen-relative control launches automatically after the matrix (unit bdex-p31_after_matrix); then: mosaic pairing (`python3 scripts/v31/mosaic31.py`), render queue jobs/p31_mosaics.txt, concat, qa31.py, page rebuild + publish, final report.** Branch nov_5_contact_graph_2_13.

## Artifact page
https://claude.ai/artifact/ScKGKjdpwQXsPhFKti1iXs (v1 01:45, partial). Rebuild: `python3 scripts/v31/page31.py "<status>" && python3 scripts/v31/site31.py "<status>"` then publish `results/phase_3_1/artifact/page.html` with the files in `results/phase_3_1/artifact/files.json` (same file path keeps the URL).

## Artifacts so far
- Physical module: `src/opportunistic_play/envs/physical_tool.py` (env `OPlayPhysTool-v0`, acquisition, contacts, frozen drive, PhysicalToolGeometry); integrity smoke `scripts/v31/smoke31.py`, video `results/phase_3_1/smoke/040_large_marker_transverse_0.030_0.00_physical.mp4`.
- Grasp synthesis: `src/opportunistic_play/grasps31/{geometry,proposals}.py`, prior `src/opportunistic_play/configs/phase31_physical_grasps.yaml`, screening `scripts/v31/grasps31_screen.py` → `results/phase_3_1/grasps/<tool>/cand_*.json`, bank `scripts/v31/grasps31_bank.py` → `GRASP_SPLIT_31.json` (frozen, copied to docs).
- Play: `scripts/v31/play31.py` → `results/phase_3_1/play/<tool>/<object>/train/` (index.json, rec_*.json, sc_*.npz with tool arrays).
- World model: `src/opportunistic_play/models/wm31.py`, trainer `scripts/v31/train31.py` → `results/phase_3_1/wm/w31`.
- Evaluation: `scripts/v31/eval31.py` (paired physical / frozen), controllers `CONTROLLERS_31.json`, manifest `MANIFEST_31.json` (432 per condition), job lists `scripts/v31/jobs31.py` → `jobs/p31_eval_*.txt`.
- Videos: `scripts/v31/video31.py` (physical replay; styles slim / slimforce; spec format of video210b). Report: `scripts/v31/page31.py` → `RESULTS_31.md`.

## Resume commands
1. Play: `rm -f jobs/p31_play.txt.done; scripts/guard/launch.sh q31_play 1G -- python scripts/guard/queue.py jobs/p31_play.txt --parallel 9 --global-prefix p31p --min-free-gb 8` (runs resume from their index.json).
2. World model: `scripts/guard/launch.sh p31_after_play 16G -- bash results/phase_3_1/logs/after_play.sh` (waits for play units, builds the wmdata view, activates opman_gpu itself, trains; resumable from checkpoints; skips if train_state.json says finished).
3. Main matrix (the automatic launcher is spent; relaunch by hand: `scripts/guard/launch.sh q31_eval 1G -- python scripts/guard/queue.py jobs/p31_eval_w31.txt --parallel 16 --global-prefix p31e --min-free-gb 8` (job lists exist: `python3 scripts/v31/jobs31.py --ctrl w31` regenerates them; finished records are skipped by eval31, the queue's .done file lists finished jobs); controls: `--ctrl w31_frozenrel --subset aux --attachments physical`, `--ctrl w31_random --subset aux --attachments physical`.
4. Random control: `scripts/guard/launch.sh q31_rand 1G -- python scripts/guard/queue.py jobs/p31_eval_w31_random_aux.txt --parallel 3 --global-prefix p31e_w31_random --min-free-gb 8`; frozen-relative control (after the matrix): `scripts/guard/launch.sh q31_frel 1G -- python scripts/guard/queue.py jobs/p31_eval_w31_frozenrel_aux.txt --parallel 16 --global-prefix p31e --min-free-gb 8`. Records made before 02:00 (strict approach + full-speed transport) are archived in results/phase_3_1/eval_v1_strict_approach and must not be mixed in.
5. Same-tool probe: `OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v31/sametool31.py --mode probe --dir base` and `--dir side` (skips existing records); MPC version `--mode mpc` (needs W31).
6. Mosaics: `python3 scripts/v31/mosaic31.py --ctrl w31` (pairs records, writes specs + jobs/p31_mosaics.txt) then `scripts/guard/launch.sh q31_mos 1G -- python scripts/guard/queue.py jobs/p31_mosaics.txt --parallel 6 --global-prefix p31v --min-free-gb 8`, then the two `results/phase_3_1/videos/mosaic_<att>_concat.sh`.
7. Report: `python3 scripts/v31/page31.py "<status>"`.

## Not done yet
Play completion; W31 training and held-out metrics; main matrix (both attachments) and controls; same-tool grasp comparison video; two ≥ 20-min 3×3 mosaics (physical, frozen) with manifests; attachment_ablation_sr.csv; grasp atlas PNG; interesting_results/31; final report, failures, memory note.
