# Phase 3.10 — run ledger

## 2026-11-16 12:32–12:40 CET: preflight

- User authorized at least twelve hours of autonomous research and paper maintenance; minimum window ends 2026-11-17 00:32 CET.
- Read original Phase 3.9 handoff/report. Original run is closed; its evaluated holdout cannot be reused as untouched.
- Found existing decomposition/texture fixes, not yet used to regenerate all training data.
- Installed requested upstream writing skill under `skills/embodied-ai-paper-writer` using the Codex installer; full skill reading in progress.
- Host GPU accessible outside the restricted tool sandbox: RTX 3080 Laptop, 8 GB. Host memory available approximately 21 GB; free disk approximately 17 GB. Chrome and Claude remain running. No process was terminated.
- Wrote a plan before implementation and repository writing instructions.

## Phase-number correction before implementation

- User confirmed Phase 3.9 is complete and the new work is Phase 3.10.
- Moved this turn's two new planning files to `docs/cross_effector_wm_3_10/`; no historical Phase 3.9 file or experiment record was changed. New code/results/videos/paper use v310 / phase_3_10 / interesting_results/310.
- Active goal was created under the originally requested phase label; its scientific scope and twelve-hour minimum remain, with Phase 3.10 as the authoritative output namespace.

## User-directed stop and documentation handoff — supersedes execution window above

- User subsequently instructed: “stop after finishing the 2 md files” and will ask Claude Code to execute the twelve-hour Phase 3.10 plan. Codex therefore stopped experiment execution and narrowed the deliverable to documentation.
- The preflight service `bdex-p310_preflight_anchor.service` had started; it was explicitly stopped. A subsequent `systemctl --user list-units 'bdex-p310*' --all` showed zero loaded units. No completed Phase 3.10 trial files were present when checked; startup log preserved at `results/logs/p310_preflight_anchor.log`. No unrelated process was stopped.
- Completed `PLAN_310.md` as a Claude Code execution contract, including current state, resource limits, corrected-geometry protocol, two-graph collection, executor-aligned hierarchical prediction, safe edge manipulation, diverse grasps, matched baselines, promotion gates and artifact requirements.
- Completed `paper/PAPER_SKETCH_310.md` as the companion paper-style methodology and validation draft, retaining the user's title and contribution structure. The installed writing skill and applicable section/flow playbooks were read and applied; primary-source reference pages were checked. Full-paper reproduction audits and quantitative findings remain pending.
- Markdown source targets a five-page paper layout; no PDF pagination is claimed. The skill's automated convention audit is LaTeX-specific and was not presented as a Markdown validation.
- The original minimum end timestamp is no longer operative for Codex. Claude Code should start a fresh twelve-hour active research window on takeover. Historical Phase 3.9 records and the existing tracked user edit were preserved.

## 2026-11-16 13:00–13:37 CET — Claude Code takeover, Gate A, launch (12-hour active window starts 13:00)
- 13:00 takeover: read PLAN_310, the paper sketch, AGENTS.md / CLAUDE.md shared writing standard and the writing skill (SKILL.md in full). No Phase 3.10 unit running; preflight log of the stopped Codex unit inspected (startup warnings only, no trial record). jobs/p38_play_full.txt left untouched. Host: 20 threads, 31 GB RAM (≈ 21 GB available with Chrome open), RTX 3080 Laptop 8 GB idle, 17 GB disk free.
- 13:03–13:12 Gate A.1 geometry audit (scripts/v310/geom_audit310.py → results/phase_3_10/audit/geom_audit310.json): 36 objects, no one-hull fallback; PhysX raycast probe finds top-surface concavity reachable from above (≥ 5 mm below the hull on ≥ 3 % of an 11 × 11 ray grid) on 23 objects; multi-body rule excludes one scan (3 separated bodies). Mass under the decomposition-volume rule: 0.24–1.12 × the hull rule (median 0.94). First probe run was invalid (wrong PhysX hit attribute: every ray counted as a miss); fixed and rerun.
- 13:12 Gate A.2 (code audit): table 2 m × 2 m centred at the robot workspace; object-loss check |x|, |y| > 0.42 m; TCP workspace x ∈ [−0.42, 0.18], y ∈ [−0.36, 0.36] m. The physical table edge (1 m) is unreachable, so table-edge routes need a new finite-table scene; not implemented in this run (RESULTS §1.2).
- 13:14 FULL310 (348 trials: smoke 36, dev 108, hold 177, spare 27), DEVFACE310 (71 face-change dev trials), TRAIN310 (295 training roots) generated (scripts/v310/manifest310.py).
- 13:15–13:27 Gate A.3 restore (scripts/v310/restore310.py): the restored measured state equals the saved one exactly, but re-executing the same candidate pool from it changes 14 of 64 outcomes by > 10 e38 units and 8 of 64 face-change labels; a one-tick primer, a contact-breaking lift primer, PhysX pack/unpack and disabled sleeping do not remove it. Closed-loop evaluation from reset is reproducible (two processes, identical success tick and final error on 2 / 2 trials). Shadow audits perturb the subsequent closed loop (1 of 2 smoke trials changed outcome).
- 13:29 pre-registration written (RESULTS §0) and committed (5e8b247d) before any development result; q310_dev launched (3 workers). 13:33 q310_cf launched (3 workers) after a one-root smoke (20 rows, 14 s).
- 13:35 ranking-consistency fine-tuning smoke on the first CF310 rows (GPU env opman_gpu; the opman env has CPU-only torch): 1,335 ranked pairs per epoch, loss decreasing.
## 2026-11-16 13:37–14:31 CET — queues running
- 13:38 q310_cf and q310_dev relaunched with 5 workers each (units measured at ≈ 0.45 GB; available memory stayed ≥ 16 GB); 13:47 q310_play (1 worker, 8 corrected-geometry play contexts for the documentary, concave objects first). 11 simulation workers in total (cap 11).
- 13:40 results page v1 published (https://claude.ai/artifact/ELeaxndnzGYUF1U9SD28j6). 13:49 watcher p310_after_cf armed (fine-tune ft and rank variants on GPU, Gate B, register ours310 / ours310_ft, queue their development runs).
- 14:29 progress: CF310 154 / 295 roots; development face trials anchor 24, flat 23, oracle 19 records (RESULTS §2–3, partial). Trials take 180–250 s wall each under full load (oracle slowest), so the development baselines will need ≈ 5 more hours at 5 workers; the plan adapts by giving freed slots to the development queue when CF310 ends.
## 2026-11-16 14:31–16:00 CET — CF310 and Gate B done, Gate B negative, ours arms launched
- 14:39 P310 documentary play finished (8 / 8 contexts, 4000 charged ticks each; results/phase_3_10/play/P310).
- 15:43 CF310 finished: 295 / 295 roots, 1608 groups, 14,296 executed candidates, 741,418 charged ticks; retest 76 / 2863 (2.7 %) > 10 e38 units. 15:43–15:53 watcher: fine-tuned 310_ft_s0 (46 s) and 310_rank_s0 (245 s) on 12,431 training rows (GPU), Gate B on 176 held-out groups, registered ours310 / ours310_ft, launched q310_ours (94 jobs, 5 workers).
- 15:53 Gate B not met (RESULTS §4): regret 16.6 (anchor's model) vs 15.1 (ft) and 15.9 (rank); paired differences within noise (bootstrap 95 % intervals include 0; sign-flip p = 0.38 and 0.73); top-2 recall 0.48 vs 0.47 / 0.46. Paired bootstrap added to scripts/v310/anal310.py.
- 15:56 q310_gpudiag queued (1 GPU job at a time): quarter- and half-data fine-tunes, a second seed, train-split ranking metrics, to tell data volume, overfitting and seed noise apart.
- 15:57 validity check: the drift-before-contact flag differs between arms on 1–3 face trials (it depends on the time before first contact); this matches Phase 3.9, where flags changed with the arm. Contrasts use trials valid under both arms; anal310.py now also reports every-record contrasts (no exclusion). RESULTS §2 corrected (it had said the flags were identical for every arm).
- 15:57 development (PARTIAL, ≈ 60 % of face trials): flat310 vs anchor310 2 / 11 wins / losses (p = 0.022, 50 valid paired trials); oracle310 vs anchor310 6 / 6 (48).
- 16:08 route-pool coverage on CF310 (scripts/v310/cover310.py, offline): a within-tolerance candidate exists in 3 / 85 face-change root groups; 19 / 86 face-change explored trees reach tolerance anywhere (RESULTS §5).
- 16:11 Gate B diagnostics done (RESULTS §4): fine-tuning fits training scenes (ranking-loss model: training regret 9.3 vs 19.4) but held-out regret is flat across a quarter, half and all of the data (14.7 / 14.2 / 15.1; second seed 15.8).
- 16:12 q310_vid launched (1 CPU slot; P310 documentary: 5 contexts × first 3000 recorded ticks; WM-vs-simulator video, 44 held-out segments). Renderers scripts/v310/playvid310.py and wmvid310.py draw visited / predicted object states from the scan outline instead of the convex hull and use the catalog the P310 contexts were collected with (CATALOG_39). Smoke clip (150 ticks, 20.5 s at 1.0×) checked visually.
- 16:13 ablation mpc310 registered (anchor310 with route_every 1e9: no route step) and 34 jobs appended to jobs/q310_dev.txt (102 face-change dev trials), so the hierarchy is tested against short-horizon MPC alone under corrected geometry. Added after Gate B and before any ours310 result beyond 3 trials; not part of the pre-registered primary contrast.
- 16:14 page v4 (diagnostics, coverage tables, findings-first summary).
- 16:20 Gate D arms fixed in RESULTS §0 (addendum) before Gate C; 16:25 the holdout jobs (315 jobs, 944 trials) were appended behind the development jobs of both queues (forward in q310_ours, reverse in q310_dev; eval310 skips trials whose record exists) so the holdout starts as development slots free up. Holdout numbers are not read before Gate C is recorded (monitoring prints development panels only).
- 16:22 regret units corrected in RESULTS §4, page and paper: Gate B scores are e38 goal errors (deg + 600 × m, + 30 for a failure endpoint), not tolerance-normalised; random-choice regret on the same measure is 25.4.
- 16:24 failure taxonomy (Phase 3.6 classes) added to the analysis and page; page video staging (scripts/v310/vidpage310.py, ≤ 14.5 MB per published file, split by stream copy) and per-section video placement.
- 16:31 P310 documentaries done: 5 contexts × first ≈ 3000 recorded ticks (406.6 + 384.4 + 398.7 + 399.7 + 425.2 s = 33.6 min at 1.0×; results/phase_3_10/videos/play/, concatenation play310_documentary.mp4); frames checked at start, middle and end of each (scan-outline ghosts, labels, reset cards). WM-vs-simulator video started 16:30.
- 16:27 in-loop coverage from the oracle's simulated route pools (cover310.inloop, PARTIAL with the oracle's development records): 20 of 570 route decisions in 55 valid face-change trials had a candidate within 30 units of the goal; trials that ever had one succeeded 13 / 17, the others 4 / 38.
- 16:31 page v5 published with the five documentaries.
## 2026-11-16 16:33–17:08 CET
- 16:58 WM-vs-simulator part 1 finished: only 129 segments lie in wmvid38's validation-root subset of P310 (737 s = 12.3 min, short of 20 min), so a disjoint part 2 from the remaining roots (OPLAY_WM_ROOTS=rest in scripts/v310/wmvid310.py; sidebar says "unseen play root"; none of P310 was used to train L1 or L2) started 17:06 (110 segments). Frames of part 1 checked.
- 17:07 WM accuracy from the part-1 manifest (RESULTS §6): median settled-rotation error L1 13.5°, L2 19.3°, no motion 18.1° (129 segments).
- 17:07 development (PARTIAL): anchor310 21 / 71 valid face trials, flat310 12 / 68, oracle310 20 / 65, ours310 9 / 42, ours310_ft 8 / 39; flat vs anchor 3 / 12 (p = 0.035); oracle vs anchor 8 / 7; ours310 vs anchor 2 / 5 (41 paired); in-loop coverage 25 / 713 oracle route decisions near the goal (RESULTS §5).
- 17:08 hourly update of RESULTS, HANDOFF, RUN_LOG, UPDATES; page rebuilt and republished.
- 17:13 WM part 2 rendered only 36 segments (193 s): wmvid38's selection keeps one segment per (context, family) when the pool exceeds n. Archived as results/phase_3_10/videos/wm310/superseded/wm310_b_unique36.* (not published); 17:18 part 2 re-rendering with OPLAY_WM_UNIQUE=0 (face changes first, then the rest in shuffled order), 100 segments, to bring the WM video above 20 min.
- 17:39 WM part 2 done (100 segments, all support-face changes, 623.8 s); WM video total 1360.8 s = 22.7 min. Frames checked (an L1 entry-failure segment shows a labelled dark panel). RESULTS §6 final over 226 segments. 17:40 page v7.
- 17:41 shadow audit queued in the free video slot (jobs/q310_vid.txt, p310s_00–14): anchor310_shadow on 15 valid failed anchor face-change dev trials (first 15 in sha256(id:310fail) order) for the failure decomposition (scripts/v310/fail310.py); PRIVILEGED diagnosis, audits perturb the closed loop (§1.3), never used in paired contrasts.
