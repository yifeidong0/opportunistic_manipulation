# Phase 2.10b (research iteration 2.11) — live plan

Started **2026-11-04 13:47 CET**; hard deadline **2026-11-05 09:47 CET** (20 h). Instruction: `PHASE_2_10B_CLAUDE.md`. Branch `nov_4_cross_effector_2_10b`.
Machine: 20 CPU threads, 31 GB RAM (Chrome open: experiment slice capped, at most 12 simulation jobs, 6 GB free-memory floor), RTX 3080 Laptop 8 GB (one training job at a time), disk 74 GB free.

## Hypotheses and decisive experiments

- **H1 — transfer-guided efficient play.** Contact-effect experience of source tools (geometry-aware atlas: object-frame contact point and normal, lever arm, support and fixture context, contact-mode transition, realised effect) makes a new held tool B learn dynamics and downstream success with fewer B interactions than uniform, disagreement, disagreement + novelty, and the Phase 2.10 cross-tool library. Decisive: matched-budget learning curves (B play 0 / 5k / 25k ticks; 2k / 10k if throughput allows) for 2 B tools (banana, sponge; no play data in any phase), arms P0-P5, fixed WM validation panels (uniform and mode-balanced) and a fixed downstream MPC panel (`MANIFEST_210B_bpanel.json`). Falsified if P4 is not better than P0 and P3 beyond seed noise, or if the shuffled-atlas control P5 matches P4.
- **H2 — goal-conditioned value from play.** A reachability model V(s, g, effector, object, fixture geometry) trained by hindsight relabelling of goal-free play (a) guides play goal selection and (b) pre-ranks a cheap pool of 256 MPC proposals through the outcome model's predicted successor (V alone cannot rank actions), separately from (c) a terminal V term. Decisive: calibration on held-out play, proposal coverage and closed-loop SR of M0-M5 on the development panel at equal scored-proposal budgets, against a geometric distance pre-ranker (M2). Falsified if M3 is not better than M2 / M1.
- **Secondary:** scored proposals K = 24 / 48 / 96 / 192; episode cap 300 / 400 / 600 / 800 (default 600); single-fixture utility (with vs removed, same valid goals); short multi-stage / fixture-affordance proposals only if time remains.

## Benchmark (frozen 14:15, before any 2.10b result)

`SPLITS_210B.json`: 15 training tools (2.10's 10 + tennis ball, flat screwdriver, cup 065-a, sponge, banana) / 5 held-out (2.10's large clamp, knife, scissors, toy airplane + baseball); targets 21 / 15 / 3 dev as 2.10; 0 or 1 fixture (2.10 single recipes: train for play/dev, val = official ID, ood = official OOD, new dev-OOD set). `MANIFEST_210B_{dev,official,bpanel}.json` (`scripts/v210b/make_manifest210b.py`, rules in `src/opportunistic_play/bench210b/goals210b.py`): random stable poses (screened: settle, margin >= 8 mm, no fragile upright elongated poses), rotation >= 60 deg, displacement >= 6 cm in three bands, success 30 deg / 3 cm with 3 settled ticks, immediate stop at success, goals clear of the fixture (footprint >= 2 cm + 10 % extent, success disc, unobstructed sweep). Controller-free validity (`scripts/v210b/validity210b.py`, `VALIDITY_210B_*.json`). Official: 36 cells x 30 = 1,080 trials.

## Schedule (elapsed from 13:47) and gates

| Window | Work | Gate / output |
|---|---|---|
| 0:00-1:00 (done 14:15) | audit, CLAUDE.md video rules, splits, goal sampler, manifests, validity, protocol changes in the runner, smoke test | all dev/bpanel trials valid; runner stops at success |
| 0:30-3:00 | early ablations on the 144-trial dev panel: ours210 at 800 ticks (caps 300/400/600 read from the same runs: the runner's decisions do not depend on the cap, checked by a 300-tick subset), K = 48/96/192 at 600 | `EARLY_ABLATIONS_210B.md` + status page by ~17:45 |
| 0:30-5:00 | H1: atlas, arm E (P4) and F (P5), B play arms on 5 training objects, validation play on 3 others, fine-tunes at 5k/25k, WM error | gate: mode-balanced WM error and rare-event coverage |
| 2:00-7:00 | H2: relabelled dataset, V ensemble (GPU), calibration, M2/M3/M4/M5 in MPC210, dev runs; V-guided play arm on one B | gate: coverage + SR vs M2 at equal K |
| 7:00-11:00 | combine supported pieces; final WM with all 15 training tools; fixture paired subset; select controller on dev only | `FROZEN_210B.json` |
| 11:00-16:30 | official: frozen 2.10b controller and the 2.10 frozen controller on 1,080 trials at 600 ticks; held-out WM prediction tests ID/OOD | locked results |
| 16:30-20:00 | artifact (new page, video rules), reports, handoff | final |

## Outcome against the plan (2026-11-05 08:30)

Benchmark, validity, early ablations (K, caps), H1 (8 play arms, equal-budget fine-tunes, WM error, partial downstream), H2 (V calibration, coverage suite, M0-M5 closed loop, V-guided play), controller freeze, official evaluation of frozen and baseline controllers, held-out WM prediction, development fixture utility, post-hoc improvement loop and iterative official subset: done. Lost time: a GPU OOM of the 15-tool WM (55 min), an H1 budget-accounting bug (first fine-tunes invalid, redone), a variable clash in the fix (one more GPU round), four systemd-oomd kills of the whole slice overnight (about 2 h). Not done: official fixture-removed twin, H1 collection seed 2, explicit multi-stage effect-graph planning (M6), complete video set (rendering at the end).
