# Phase 2.10b run log (timestamped CET)

| Queue / job list | Content | Snapshot | Started | Status |
|---|---|---|---|---|
| `jobs/p210b_val.txt` (q210b_val) | controller-free validity, dev + official + bpanel | s0 | 13:58 | dev, bpanel done; official running |
| `jobs/p210b_early.txt` (q210b_early) | ours210 at 800 ticks + K 48/96/192 at 600, dev panel | s1 | 14:16 | running |

- 13:47 Start. CLAUDE.md artifact video rules appended (commit 79d5ddc).
- 14:05 Splits frozen (`SPLITS_210B.json`, sha 787af290). 14:10 manifests dev (144), official (1,080), bpanel (96) generated (`MANIFEST_210B_*.json`).
- 14:12 Smoke test: reposition success stops at tick 27; reorientation with a fixture runs to 600 ticks (72 s); repose succeeds at tick 481.
- 14:16 Early ablations queued (12 parallel, 6 GB floor).
- 14:19 V trained (3 min, GPU) -> results/oplay210b/value/v1 (value_eval.json). 14:22-14:27 r0 fine-tune.
- 14:31 Queues re-prioritised (ablations at 16 global slots, play at 13; queues re-read job files, lists rebuilt from disk). H2 dev queue `p210b_h2a` (M3, M2, M4, M5; 576 trials, snapshot s5) launched at 16. GPU chain `jobs/g210b_gpu.txt`: v1, r0, then H1 fine-tunes as each arm's play is complete, then WM error on the validation panel.
- H1 downstream MPC job list `jobs/p210b_h1m.txt` (ours210, r0, E25, A25, D25, F25, B25, C25, E5, A5 on bpanel) written, launched after the fine-tunes.
- 14:36 New artifact page published (live status, early ablations partial): https://claude.ai/artifact/BpqkyYjw62bPefqKMDDkNC
- 14:41 H2 dev queue paused (running jobs continue) so the H1 play gets CPU slots; play queue at 16. Kill test passed: a killed eval job's unfinished trial is re-listed by the rebuild, its finished trial kept.
- 14:45 H2-play arms G (V-guided goal selection on top of E) and H (distance heuristic) added: jobs/p210b_play_gh.txt (banana + sponge, 5 objects x 5k, snapshot s7); fine-tunes appended to the GPU chain.
- 14:49 H2 coverage suite c1 queued (jobs/p210b_cov.txt, 144 dev trials, first decision, 4 rankers' heads of 12 labelled by simulation; snapshot s8).
- 15:40 All H1/H2 play and the WM test pool complete. Coverage suite c1 scored (137 decisions). B-panel zero-budget queue paused; H2 dev queue resumed with m6_fixaff (dev fixture cells) and ours210 on the fixture-removed twin appended.
- 15:41 Page republished (version 1793803279-dd8f): coverage diagnostic + partial early ablations.
- 16:58 c10b training (16:00) had crashed with CUDA OOM at the 0.5 memory fraction; the WM-test job waited on it. Re-queued c10b first at fraction 0.85 (jobs/g210b_gpu2.txt), then WM test, then the equal-budget H1 fine-tunes. ~55 min of GPU time lost.
- 16:59 Page v4 (1793807973-b536): early ablations ~70 % (K 48/96/192: -2.0/+3.0/+5.1 points paired, intervals include 0, 1.8-4.3x planning time), H2 dev partial (M3 V pre-rank +9.4 [-1.6, 20.3] on 64 trials).
- 17:56 c10b trained (17:21; first attempt 16:00 crashed with CUDA OOM at fraction 0.5, ~55 min lost). The equal-budget H1 fine-tunes then all failed at start (my cap code reused the trainer's variable name 'left'), fixed (b_left, snapshot s10); the held-out WM test found 0 rollouts (roots must be the 12 group folders). Re-queued: jobs/g210b_gpu3.txt.
- 18:52 K ablation complete; EARLY_ABLATIONS_210B.md final for K and caps; page republished (1793814746-d328).
- 18:53 Video selection rules fixed in scripts/v210b/make_videos210b.py (before the official run).
- 19:38 Official validity had stalled at 800/1080 (queue lost); relaunched for the remaining 280. Official run of the baseline (ours210, Phase 2.10 frozen controller; fixed before 2.10b, independent of the 2.10b freeze) started: jobs/p210b_offb.txt, snapshot s10.
- 20:00 FROZEN_210B.json written (c10b_m0, snapshot frozen). Official run of the frozen controller started: jobs/p210b_offo.txt (1,080 trials, 600 ticks).
- 20:01 Page republished (1793818877-6422): frozen status, H1 equal-budget WM error, held-out WM prediction.
- 20:58 Official: frozen 624/1080, baseline 162/1080 (interim not reported as a result). Chained: x210b_after_off (official fixture twin, then H1 seed-2 play), GPU queue q210b_gpu4 (seed-2 fine-tunes + WM error).
- 21:55 Frozen controller official run complete (1,080). Baseline 273/1,080: H1 B-panel queue paused so the baseline gets the slots (resume: rebuild jobs/p210b_h1n.txt from disk).
- 22:59 Improvement round 1 launched (q210b_r1: dev2 x {r1_all, c10b_m0, r1_ws, c10b_m3, r1_hold}, dev x {r1_all, r1_ws}; snapshot s11). Postponed: x210b_after_off chain (fixture twin, H1 seed 2), H1 B panel.
- 00:49 Iterative official run of r1_m3h launched (jobs/p210b_iter1.txt, snapshot s11). Video slot renders queued (jobs/p210b_vid.txt; concat: bash jobs/p210b_vid_concat.sh).
- 01:43 Video queue had been killed at 00:56 (9 simulators per mosaic slot exceeded the slice memory; SIGKILL). Renderer now opens one simulator at a time and stacks panel segments with ffmpeg (tested: 2 min per 9-panel slot, low memory). Re-queued as q210b_vid2 (snapshot s13).
- 02:42 Restarted after the oomd kill: q210b_iter2 (r1_m3h, declared 540-trial subset, jobs/p210b_iter2.txt), q210b_vid3 (videos, snapshot s14).
- 08:18 Session resumed. Iterative subset complete (540/540). Video queue had died again overnight (oomd); restarted with at most 3 renders and a 10 GB free floor (q210b_vid4), page videos first. Stale H1 seed-2 GPU wait stopped (seed-2 play never ran).
- 08:19 Page republished with final numbers (1793863158-36a0); videos still rendering (q210b_vid4, 3 at a time).
- 08:23 Chrome opened: experiment slice capped at 10 GB (runtime); only video renders run (at most 3, ~0.8 GB each).
- 08:38 Videos built (QA: slots complete, 30 fps = 0.6x) and published with the page (1793864321-0f2b): overview 2x3 (clean + forces) first, overall mosaic, pairs x3, fixture pairs, H1 pairs. Copies in interesting_results/210b (+ README, slot files). Rendering: force-annotated overall mosaic, baseline mosaic slot 0 (5 GB jobs, 3 at a time, slice 10 GB).
- 08:48 Re-render after the ghost rule (q210b_vid7, snapshot s15, 3 at a time, 5 GB per job, slice 10 GB).
- 08:52 Mosaics respecified (6 successes + 2 failures, no blanks); re-render queue q210b_vid8 (44 slot jobs, 3 at a time; finished slots skipped).
- 08:55 Page (1793865321-339a): video section moved directly under the title; 2x3 overview (no outline for orientation-only goals) republished. Remaining renders continue (q210b_vid8).
- 08:58 Force arrows enlarged and labelled; force clips re-rendering (q210b_vid9, snapshot s16): 2x3, force mosaic first.
- 09:05 PAUSED by the user: all units stopped (render queue q210b_vid9 and its jobs); partial slot files removed. Resume: see PHASE_2_10B_HANDOFF.md (video section).
- 10:02 RESUMED by the user. Render queue q210b_vid10 (3 at a time, slice 10 GB). Force-annotated overall mosaic (8/8, QA pass) and 2x3 published (page 1793869369-2c65); copies in interesting_results/210b.
- 10:17 All videos rendered (QA: every slot present, 30 fps = 0.6x); page published with all 9 videos (1793870241-4326); copies in interesting_results/210b. Slice cap back to 18 GB. Phase complete; no unit running.
