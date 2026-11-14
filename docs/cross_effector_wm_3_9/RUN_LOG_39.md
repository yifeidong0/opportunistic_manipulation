# Phase 3.9 — Run log and effort ledger (updated in place)

## Effort accounting
| quantity | value | note |
|---|---|---|
| instructions received | 2026-11-14 ≈ 00:30 CET | CLAUDE_INSTRUCTIONS_39.md; "at least 11 hours" |
| active work start | 2026-11-14 00:31 CET (planning overlapped with the end of Phase 3.8) | |
| active work so far | 7.2 h (14:49; queue waits not counted) | counted only while working; queue waits not counted |
| wall-clock since start | 14.3 h (14:49) | queue runs continuously (10 CPU workers) |
| minimum (11 h) reached | yes, wall-clock (11:31) | active work 6.0 h; the queue ran continuously; the seed-1 replication and the final videos run past it |

## Entries
## 2026-11-14 00:31–00:55 — planning and setup
- Code audit by a search agent (00:40): object/tool density 300 for every asset (density table path wrong); tick-model training without fixture yaw (inference uses it); no physics randomization; grasp transform is a model input (new grasps representable); no earlier grasp optimization, only selection.
- PLAN_39.md written before any run. dr39.py; eval36/eval38 patched (default off; atomic replace after compile check; Phase 3.8 D2 jobs unaffected).
- CATALOG_39 built (guarded, 1 worker): 233 grasps on 20 core tools. FULL39 built: 521 trials, DEV39 180, LOCKED39 341.
- play39 smoke (1 scene, 2,315 ticks, wood block @ scale 1.12, density 193, 5 face changes): phys recorded per scene; L1 --nfix 1 GPU smoke (20 steps) fine.
- Eval smoke of ours38b_s on two DEV39 trials launched (00:55).
## 2026-11-14 01:00–01:35 — queue launched; D2 decides the H1 tests
- 01:00 q39_main (1 worker) → 01:32 q39_main2 (10 workers) after Phase 3.8 D2 drained. Queue: 93 P39 play jobs, 20 grasp-capability jobs (k = 12 states per tool), 120 DEV39 baseline jobs (ours38b_s, ours36), then 120 H1-variant jobs, then TRAIN39 generation. Watcher starts after_P39.sh when all play jobs are done.
- Smoke results: eval on FULL39 works (records carry phys, scaled names, G39 grasps); graspcap on the knife (1 state × 12 grasps, ≈ 10 s each) separates grasps (progress 0.00–0.55).
- D2 (Phase 3.8, RESULTS_38 §5.15) → H1 variants hyb39_top99, hyb39_sig10 (CONTROLLERS_39.json). eval38 hooks added (CONTROLLERS_39 merge, grasp_policy opt39, n_top, l2_root; defaults unchanged).
## 2026-11-14 01:35–02:16 — tooling while the queue runs; P39 complete
- Added: CONTROLLERS_39 (hyb39_top99, hyb39_sig10, hyb39_gopt, hyb39_m39), graspopt39 / graspfig39 (tiles test: knife grasps render correctly), video36 physics-aware rendering + sidebar lines (smoke video checked at 8 s: scaled object, grasp, physics lines), video39 wrapper, cmp38 FULL39 mode (scripts/v39/cmp39.sh), physics probe generator (queued), METHOD_39.md.
- 02:16: P39 play complete (93 / 93; 878,952 ticks; RESULTS §3). after_P39.sh launched (p39_after, 10 G): segments → l1_39 (GPU) → l2_39all_s0 (GPU) → held-out macro table. Watchers: grasp capability → GRASP_OPT_39 + sheets + hyb39_gopt jobs; models → hyb39_m39 jobs.
## 2026-11-14 02:47 — retraining failure and fix
- p39_after: segments built (seg38_39P, seg38_39all); l1_39 training ran out of GPU memory at iteration ≈ 200 (8.03 M ticks, 191,571 episodes, 128 object tables; per-process cap 0.5 × 7.66 GB). Fix: OPLAY_GPU_FRACTION 0.9 (no other GPU job runs; renders use the CPU backend). Relaunched as p39_after2 (segments skipped; training restarts from step 0 because no checkpoint had been written). Watcher re-armed (queues hyb39_m39 when l1_39 and l2_39all_s0 exist).
## 2026-11-14 03:38 — grasp choice; queue reordered
- 03:37 grasp capability complete (20 / 20 tools); GRASP_OPT_39.json written; sheets drawn (tiles pending); 60 hyb39_gopt DEV39 jobs queued (RESULTS §2b).
- l1_39 training past step 400 at 4.6 GB GPU (fraction 0.9). DEV39: ours38b_s 72 / 180 at 03:37 (slower than planned: graspcap took ≈ 80 min).
- Queue reordered: the 60 ours36 DEV39 reference jobs moved behind the H3 jobs (q39_main2 stopped, q39_main3 relaunched; running units adopted), so every variant-vs-ours38b comparison completes first.

## 2026-11-14 03:38–04:27 — baseline and freeze rule
- p39_after2 (GPU fraction 0.9): l1_39 and l2_39all_s0 trained; 60 hyb39_m39 jobs queued by the watcher. ours38b_s DEV39 complete 04:08 (109 / 180, RESULTS §5.0).
- 04:27 freeze rule for ours39 written into PLAN §5b and committed (06211987) before any DEV39 variant result.
## 2026-11-14 05:23–05:29 — H1 results; sweep stage registered
- H1 (RESULTS §5.1): hyb39_top99 116 / 180 vs 109 (+7, p 0.14; face +4, yaw +3, reposition 0) → kept by §5b; H1 threshold (face +8 pp) narrowly missed. hyb39_sig10 107 (−2) → not kept.
- Held-out macro table (gateB_39) written to RESULTS §4: P39-trained L2 better than the deployed 3.8 L2, level with the 3.8 all-segment L2.
- Failure counts under hyb39_top99 (object pushed out of reach 16, routes cut by the chunk cap 78 / 333) → three one-factor sweeps on hyb39_top99 registered in PLAN §5c before they ran: edge risk 3.0, routes every 5 ticks, chunk cap 120. eval38 gained a default-off `planner36` override (anchor planner config) for the edge sweep; smoke trial launched (p39_smoke_edge3).
- Queue: 180 sweep jobs and 228 LOCKED39 jobs for the fixed baselines (ours38b_s, ours36) appended to jobs/q39_main.txt (the queue re-reads the file). LOCKED39 records are not read until ours39 is frozen.
## 2026-11-14 05:30–06:06 — probe, H2, queue reordered
- 05:55 physics probe (24 trials, hyb39_top99, spare 11th worker) done: light 5 / 8, nominal 5 / 8, heavy 4 / 8 (RESULTS §5.6). Video queue q39_vid (1 worker, gated on the probe unit by --global-prefix p39_drprobe): grasp sheets redrawn with tiles, cmp39_top99 (17 slots) rendering, probe39 (8 slots) queued.
- 06:03 H2: hyb39_gopt 125 / 180 vs 109 (p 0.007; valid-under-both 109 vs 94 / 157, p 0.008) → kept; H2 met on DEV39 (RESULTS §5.2).
- 06:05 PLAN §5d (before any sweep job started): combination hyb39_t99g (top99 + optimized grasp) and the three sweeps re-based on it (hyb39_tg_*); the hyb39_t99_* sweep jobs were removed unrun. q39_main3 stopped, jobs/q39_main.txt reordered (m39 → t99g → sweeps → ours36 DEV39 → LOCKED39 baselines), q39_main4 launched; running units adopted, every adopted job's records verified on disk.
## 2026-11-14 06:06–07:13 — H3, combination, base change
- 06:34 H3: hyb39_m39 111 / 180 vs 109 (p 0.85) → not kept; fewer objects lost (11 vs 21) (RESULTS §5.3).
- 06:49 q39_vid finished: grasp sheets with tiles, cmp39_top99 (17 slots), probe39 (8 slots), cmp39_gopt (32 slots); concatenation job p39v_concat1 launched 07:13.
- 07:10 hyb39_t99g (top99 + optimized grasp) 118 / 180 < hyb39_gopt 125 → by §5b / §5d ours39 is built on hyb39_gopt (RESULTS §5.5). PLAN §5e written before any sweep result was read: sweeps re-based on hyb39_gopt (hyb39_go_*). q39_main4 and the ten running hyb39_tg_edge3 units stopped (systemctl --user stop per unit); 55 hyb39_tg_edge3 records left on disk unread; jobs/q39_main.txt rewritten (go sweeps before ours36 DEV39 and the LOCKED39 baselines); q39_main5 launched 07:12.
## 2026-11-14 07:15–09:05 — D3 launched, sweeps, freeze, LOCKED39 started
- 07:15 diagnostic D3 (PLAN §5f; hyb39_gopt_orc, oracle route ranking, PRIVILEGED) on the 56 DEV39 face trials: q39_diag, 1 worker, 2 trials per job.
- Sweeps on hyb39_gopt (RESULTS §5.5): edge3 123 (07:57), re5 124 (08:34), ch120 125 (09:02) vs 125 → none kept. Correction: the "chunk" route-ending label also counts routes ended by success or the episode budget; only 17 of 333 routes reached the 80-tick cap (RESULTS §5.1, PLAN §5g).
- 09:03 **freeze: ours39 = hyb39_gopt** (scripts/v39/freeze39.py; identical config, `frozen_from` recorded; no LOCKED39 record read before). q39_main5 stopped; jobs/q39_main.txt reordered (LOCKED39 ours39 → ours38b_s → ours36, then the remaining ours36 DEV39 jobs); q39_main6 launched.
- Incident 09:04–09:06: the reordered queue did not adopt 7 ours36 DEV39 units that q39_main5 had just started (their jobs moved to the end of the file), so 18 CPU workers ran for ≈ 2 min (limit 11). Stopped those 7 units (systemctl --user stop per unit); they rerun at the end; no finished record lost (ours36 DEV39 99 / 180 at that time).
## 2026-11-14 09:06–10:21 — LOCKED39 ours39 done; D3 done; ours39 videos
- 09:5x LOCKED39 ours39 complete (341 / 341; ≈ 50 min with 10 workers); ours38b_s started.
- 09:55 ours39 mosaic (mos39: 9 panels × 10 episodes, 7 successes then 3 failures per panel, from ours39's LOCKED39 records only) and overview (ov39) planned; 96 render jobs in jobs/q39_vid.txt; q39_vid2 gated on the D3 unit (--global-prefix).
- 10:20 D3 complete: oracle ranking 22 vs 15 of 56 face trials (8 / 1, p 0.039), all of the gain in fixture scenes (RESULTS §5.7).
## 2026-11-14 11:54–12:01 — H4 result; seed-1 replication pre-registered
- 11:54 LOCKED39 complete for ours38b_s and ours36; watcher ran both comparisons (results/phase_3_9/analysis/cmp_<b>_ours39_locked39.json). ours39 250 / 341, ours38b_s 231, ours36 230 → H4 met (RESULTS §6). q39_vid2 had finished all 90 mosaic and 6 overview slot renders at 11:13.
- 11:56 v39_stack (guarded, 6 G): ov39 assembled (238.9 s = 2,365 ticks + 6 × 0.4 s separators, 1.0× checked); mos39 panels concatenated and stacked (the final re-encode uses 6 ffmpeg threads for a few minutes).
- 11:57 cmp39_final planned (plans39 compare logic, 10 rows where ours39 succeeds and ours38b_s fails, then 5 reverse, hash order; 852 s at 1.0×); q39_vid3 (4 workers).
- PLAN §5h (seed-1 replication of LOCKED39, reading rule) committed (905a15b6) before q39_s1 started at 11:59 (342 jobs of 3 trials, interleaved ours39 / ours38b_s / ours36; 3 workers while 7 others run).
- site39.py: go_* sweep names, ours39 one-sentence description, seed-1 section, resume commands; tg_* and the oracle diagnostic kept out of the DEV table with a note.
## 2026-11-14 12:04–13:01 — DEV reference, final videos, seed 1 running
- 12:04 ours36 DEV39 complete: 123 / 180 (vs ours38b_s 109, p 0.007; vs hyb39_gopt 125, p 0.85) → RESULTS §5.4, caveat in REPORT §0 / §3.
- 12:04–12:08 cmp39_final (15 rows, 852.5 s), fail39 (4 rows × 3 classes, 242 s), cmp39_d3 (12 rows, 714 s) rendered (q39_vid3, 4 workers) and assembled; mos39 447.2 s (= 4,432 ticks + 10 × 0.4 s), ov39 238.9 s. QA frames: synchronized ticks, sidebars, frozen end frames. cmp39_d3 showed the raw tag hyb39_gopt_orc in the oracle column's sidebar → name added to plans39.METHOD, re-rendered 12:10–12:23 (1 worker).
- q39_s1 relaunched as q39_s1b (7 workers, 12:08) and q39_s1c (10 workers, 12:09) once the renders and DEV jobs ended; no reorder, running units adopted (10 eval units verified).
- 12:24 page built locally (76.6 KB, 65 files, 245.4 MB; cmp39_gopt added next to §5.2); 12:25 interesting_results/309 (440 MB, README).
- 13:01 seed 1: 97 / 341 trials with all three controllers (RESULTS §6b, PARTIAL). Disk 17 GB free (99 % used) — no further large copies.
## 2026-11-14 13:01–14:01 — seed 1 running; exploratory capability-gap analysis
- 13:02 RESULTS §6a (exploratory, post hoc; scripts/v39/capgain39.py): capability gap between the chosen and the drawn grasp vs paired outcome over DEV39 + LOCKED39; same grasp → identical outcomes; gap ≥ 0.20 → 21 / 2 wins / losses; test-split tools had smaller gaps on LOCKED39.
- 14:01 seed 1: 240 / 341 trials with all three controllers (ours39 164, ours38b_s 157, ours36 158; RESULTS §6b, PARTIAL). 11 bdex units (q39_s1c + 10 workers). Disk 17 GB free. Nothing else launched.
## 2026-11-14 14:01–14:49 — seed 1 final; phase closed
- 14:03 Phase 3.8 page builder: §5.15 (D2) added (a79481f2); page rebuilt (results/phase_3_8/artifact, assets unchanged).
- 14:10 pool39.py: per-stratum counts (goal type, tool split, fixture) per seed and over both seeds.
- 14:45 seed 1 complete (q39_s1c finished; 341 / 341 per controller): ours39 237, ours38b_s 231, ours36 232. Watcher ran pool39.py and cmp39.sh locked39_s1 (results/phase_3_9/analysis/pool39_locked39.json, cmp_<b>_ours39_locked39_s1.json).
- 14:47 pool39.py: valid-under-both per seed (reproduces the seed-0 §6 row) and an exact trial-clustered sign-flip test of the two-seed gain; capgain39.py applied unchanged to seed 1 (seed-0 numbers reproduced).
- 14:49 RESULTS §6b final: reading rule PLAN §5h → not replicated (two-seed +3.7 pp < +5 pp; seed-1 gain positive over both). REPORT closed; HANDOFF updated. No bdex unit running.
- 14:54 page published as a new artifact https://claude.ai/artifact/4BD7q2GJXd5Q5CtnEHaSGH (v1–v5 = five uploads: page + 65 files, 245 MB; file list verified); Phase 3.8 page republished (J2KtTQKHiYzZVdW2b545Ve v7, §5.15). interesting_results/309/README.md and ARTIFACT_URLS_39.json record the URL.
## 2026-11-14 15:10–15:27 — geometry erratum (after closing)
- 15:10 user: videos show every object as one flat-coloured hull; objects should be textured, and collision should be a convex decomposition, not one hull. Audit: confirmed for collision since 2026-10-29 (cube_scene hull; GSO collision.ply written as the scan's hull by audit_assets.py) and for the Phase 3.9 renders (scaled objects drawn as the orange hull). Tools unaffected.
- 15:12–15:25 objdecomp.py; CoACD on 29 GSO objects (q_decomp, 10 workers; three figures OOM at 4 GB, redone at 8–10 GB); YCB pieces from ManiSkill's collision.ply. Audit: 12 / 36 objects fill < 0.75 of their hull (181 / 521 FULL39 trials). Tests 5 / 5 pass. SAPIEN's multi-convex loader segfaulted on two figures → one file per piece.
- 15:25 q_geom39 launched with the pre-fix loader, stopped within a minute (1 record removed), relaunched as q_geom39b (15:26; 120 jobs, 10 workers) with the per-piece loader.
## 2026-11-14 15:27–16:47 — geometry sensitivity on DEV39; comparison video
- 15:26–16:32 q_geom39b (10 workers): DEV39 with the convex decomposition for hyb39_gopt and ours38b_s, 360 / 360 records, all tagged object_collision = decomp.
- 16:32 geomcmp39.py: hyb39_gopt 123 vs 125 (hull), ours38b_s 111 vs 109; grasp gain 19 / 7 (p 0.029) vs 24 / 8 (p 0.007) under the hull; strongly concave objects 2 / 4 vs 5 / 2. RESULTS §7, REPORT §3, HANDOFF updated.
- 16:34 q_geomvid (4 workers): geom39 comparison video, 12 DEV39 trials of strongly concave objects (2 decomposition-only successes, 4 hull-only, 6 others), 571 s at 1.0×. No other bdex unit.
- 16:36 first geom39 render checked: main view correct (textured scan, true shape) but the sidebar goal / now thumbnails still drew the planner hull with axis-coloured facets, and the geometry labels were cut at the sidebar width. Added ScanThumb (textured scan points, z-buffered, gap fill; test: same silhouette as the hull view for the cracker box at 5 random orientations, IoU > 0.85; 6 / 6 tests pass), shortened labels, deleted the 12 first-render parts, re-rendered (q_geomvid2, 4 workers, 16:40–16:45).
- 16:45 geom39 assembled: 571.4 s (5,666 ticks at 1.0× + 12 × 0.4 s white); frames of slots 0, 1, 4, 5, 9 checked. Copied to interesting_results/309/videos/geom39. No bdex unit running.
