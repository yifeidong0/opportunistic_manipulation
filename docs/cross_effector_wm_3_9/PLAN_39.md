# Phase 3.9 — Plan: optimizing the Phase 3.8 hybrid under domain randomization, with rich optimized grasps

Written 2026-11-14 00:46 CET (before any Phase 3.9 run). Instructions: CLAUDE_INSTRUCTIONS_39.md. Program ≥ 11 h of active work. Status of each item: RESULTS_39.md; ledger: RUN_LOG_39.md; continuation: HANDOFF_39.md.

## 0. Starting point (Phase 3.8, docs/cross_effector_wm_3_8/REPORT_38.md)
- Best deployable controller: **ours38b** (ours38b_s) = hybrid of the frozen Phase 3.6 local MPC (anchor; tick model l1_38b) and uncertainty-gated macro-model contact routes (L2 38b_all_s0) executed closed-loop by the v38 primitive executor (tpivot, hpivot, seat, poke, slide), with staged orientation-first goals and workspace-edge risk. On the 360 development trials it ties the frozen Phase 3.6 controller over two seeds (243 + 243 vs 243 + 236; pooled +1.0 pp [−1.7, +3.8]).
- Located bottleneck (pre-registered diagnostic D1): ranking the same route candidates by simulated outcome lifts face-change success from 32 to 48 of 121 (p 0.002). The learned route ranking (L2 shortlist → L1 imagination → uncertainty gate) loses decisive pivots; D2 (running at the time of writing) says at which stage.
- Known defects found while planning (code audit, 00:40): (i) every object and tool mass = 300 kg/m³ × hull volume (density table path wrong; ManiSkill lists ≈ 1000 for most YCB items); (ii) the tick model is trained without fixture yaw but receives yaw at inference; (iii) only the reference grasp g0 of each tool was used in Phase 3.8 play and evaluation; (iv) no friction or mass randomization anywhere.

**Modules kept (not discarded):** MPC36 local planner and strict filters; tick model (GeomWM31 lineage) and macro model (Macro38) roles; closed-loop v38 primitives and executor; coupled two-graph collector with fixture-leaning roots (arm F); uncertainty gate; staged goals; workspace-edge risk; paired evaluation, McNemar / two-seed analysis, failure taxonomy, video pipelines (video38, plans38, site38).

## 1. Question and hypotheses
Central question: can the Phase 3.8 hybrid be made measurably better on a fresh benchmark with randomized object, tool and fixture physics and many grasps, by fixing its route ranking, optimizing grasps, training on randomized play and tuning parameters — without discarding its modules?

- **H1 (route ranking):** a deployable change to the route ranking chosen by D2's loss decomposition (L1 over all candidates, gate recalibration, or a ranker trained on simulator-labelled same-state candidate sets from play states) raises face-change success over ours38b on DEV39 by ≥ 8 pp (paired), with no loss > 2 pp on yaw / reposition.
- **H2 (grasp optimization):** choosing each tool's grasp from a rich bank by measured repertoire capability (simulated best achievable progress of the route pool from sampled states, no benchmark outcomes) raises success over a randomly drawn bank grasp by ≥ 5 pp (paired, same trials and physics).
- **H3 (randomized training):** tick and macro models retrained on all earlier play plus randomized-physics, multi-grasp play (P39; with the fixture-yaw fix) beat the Phase 3.8 models under the same controller on DEV39 by ≥ 3 pp.
- **H4 (overall):** the frozen best Phase 3.9 controller (ours39) beats ours38b and ours36 on the untouched LOCKED39 (paired, same drawn grasp and physics) by ≥ 5 pp.
Null for each: the threshold is missed. Thresholds are decision criteria, not targets to game.

## 2. Benchmark FULL39 (frozen before any controller runs on it)
- Generator: Phase 3.6 core generator (as FULL38) with salt ":39": 3 task families (reorientation, reposition, repose) × object split (21 train / 15 test assets) × tool split (15 / 5) × fixture condition (none / in-domain / held-out fixture pool), 15 fresh draws per cell; fixtures ≤ 10 mm (2, 5, 8, 10 mm), 0 or 1 fixture; thin-upright rule applied. DEV39 = 5 per cell by sha256(id + ":39dev"); LOCKED39 = the rest, untouched until the final comparison.
- **Domain randomization per trial** (independent stream sha256(id + ":phys"); declared ranges, not tuned): object density log-uniform 150–1,000 kg/m³ (mass = density × hull volume; covers the Phase 3.8 value 300 and the ManiSkill YCB value ≈ 1,000); object friction U[0.35, 0.90]; table friction U[0.40, 0.80]; tool friction U[0.40, 0.90]; fixture friction U[0.35, 0.90]; isotropic object scale U[0.85, 1.15] (unique object name per scale; starts, goals and the thin-upright rule computed on the scaled hull) if the scale smoke test passes, otherwise not randomized (reported); fixture footprint, offset, turn and height as in Phase 3.8 pools. PhysX averages the two materials' friction per pair; ranges are reported per material.
- **Grasp randomization:** each trial draws one grasp of its tool from the Phase 3.9 bank G39 (stream sha256(id + ":grasp")). Every controller sees the same drawn grasp unless it is the grasp-optimizing variant, which replaces it with its own choice (paired on start, goal and physics).
- Labels: object and tool assets were used in earlier phases and the development-third triples were played in Phase 3.8; starts, goals, physics and most grasps are new. No unseen-category claim.

## 3. Grasp bank G39 and grasp optimization
- G39 per core tool: the four CATALOG_35 grasps plus up to eight more from the same geometric proposal generator (grasps32/proposals.propose), stratified over family × station tercile × roll sextant, passing the same geometric screens and the mount check; new ids asset:h<k>; written to CATALOG_39.json (superset; CATALOG_35 unchanged).
- Grasp optimization (H2): per (tool, grasp), repertoire capability = mean over sampled training-split states (train objects, play-style roots, fixtures) of the simulated best achievable goal-progress of the route pool (oracle rollout of every candidate, as D1), plus the fraction of states with ≥ 1 executable candidate. The optimized grasp of a tool = argmax capability (ties → smaller |roll|). Uses no DEV39 / LOCKED39 outcome.

## 4. Data and models
- P39 play: arm F mechanics (coupled two-graph collector with fixture-leaning roots) on the 32 Phase 3.6 play contexts × several G39 grasps each, with the same randomization ranges per scene (recorded per scene); budget ≈ 15 worker-hours.
- Models: L1 retrained on all earlier play + P39 with fixture yaw (fix ii); L2 retrained on all segments + P39; same recipes and capacities as Phase 3.8. Ablation: Phase 3.8 models under the same controller.
- Ranker (H1, if D2 points at ranking rather than the gate): simulator-labelled candidate sets from P39 / earlier play archive states (every route candidate executed from the saved state), a listwise ranker over (L2 features, L1 imagined endpoint, candidate parameters) trained on those labels only.

## 5. Evaluation protocol
- DEV39 (≈ 180 trials) for every tuning decision; paired exact McNemar; face / yaw / reposition strata; object loss; planning time. Ablations change one mechanism at a time against ours38b on the same trials, physics and grasps.
- Parameter sweeps on DEV39 (one factor at a time, then the best combination): gate margin and spread threshold, route frequency, chunk cap, shortlist size.
- Final: one frozen ours39 vs ours38b vs ours36 on LOCKED39 (seed 0), each once; reported whatever the result.
- Privileged diagnostics (oracle route ranking) are labelled as such and never selected as ours39.

## 5b. Freeze rule for ours39 (written 2026-11-14 04:27 CET, before any variant result on DEV39)
- Each single-change variant (hyb39_top99, hyb39_sig10, hyb39_gopt, hyb39_m39) is compared with ours38b_s on the same 180 DEV39 trials (paired).
- A change is kept if its overall paired difference is ≥ +2 pp (≥ +4 of 180) and no task stratum (face, yaw, reposition) loses more than 5 pp. If both H1 variants qualify, the one with the larger overall gain is kept (they act on the same stage).
- ours39 = ours38b_s plus every kept change; if two or more changes are kept, the combination is run once on DEV39 and replaces a single change only if it is not worse than the best single kept change; if no change is kept, ours39 = the variant with the largest positive overall difference, or ours38b_s itself when none is positive (reported as a null result).
- LOCKED39 is then run once for ours39, ours38b_s and ours36 (seed 0); H4 is judged there. No further change after LOCKED39 is touched.

## 5c. Sweep stage on the kept H1 change (written 2026-11-14 05:26 CET, after the H1 results and before any sweep result)
- H1 outcome that triggered this stage: hyb39_top99 116 / 180 vs ours38b_s 109 (+7; face +4, yaw +3, reposition 0) → kept; hyb39_sig10 107 (−2) → not kept (RESULTS_39 §5.1).
- Three one-factor settings on top of hyb39_top99, each chosen from a measured failure count under hyb39_top99 (not from outcomes of the setting itself):
  - hyb39_t99_edge3: workspace-edge risk weight 3.0 instead of 1.0 for the MPC36 anchor and the route risk (object pushed out of reach = largest failure class, 16 / 180; 11 of them while MPC36 acts);
  - hyb39_t99_re5: routes considered every 5 ticks instead of 10;
  - hyb39_t99_ch120: route chunk cap 120 ticks instead of 80 (78 of 333 executed routes were cut by the cap).
- Each is compared paired with hyb39_top99 on the same 180 DEV39 trials; kept under the §5b rule (≥ +4 of 180, no task stratum loses > 5 pp). If several qualify they are combined.
- Combination run (hyb39_comb): hyb39_top99 + every kept sweep setting + H2 (optimized grasp) if kept + H3 (retrained models) if kept, run once on DEV39. ours39 = hyb39_comb if it is not worse than the best single kept configuration, otherwise that configuration. If nothing beyond hyb39_top99 is kept, ours39 = hyb39_top99 and no combination run is needed.
- Selection bias: ours39 is picked from ≥ 7 configurations on the same 180 DEV39 trials, so its DEV39 gain is optimistic; LOCKED39 (341 untouched trials) is the only unbiased comparison.

## 5d. Amendment: sweeps re-based on top99 + optimized grasp (written 2026-11-14 06:04 CET, after the H2 result and before any sweep job started)
- H2 outcome: hyb39_gopt 125 / 180 vs ours38b_s 109 (+16, p 0.007; face +5, yaw +7, reposition +4; on the 157 trials valid under both, 109 vs 94, p 0.008) → kept by §5b. Two changes are now kept (hyb39_top99, hyb39_gopt).
- The two-change combination hyb39_t99g (top99 + optimized grasp) runs now on DEV39 (it is the §5b combination of the kept changes so far).
- The three §5c sweep settings (edge risk 3.0, routes every 5 ticks, chunk cap 120) are re-based on hyb39_t99g (hyb39_tg_edge3, hyb39_tg_re5, hyb39_tg_ch120; the hyb39_t99_* versions never ran) and each is compared paired with hyb39_t99g; kept under the same rule (≥ +4 of 180, no task stratum loses > 5 pp).
- ours39 = hyb39_t99g + kept sweep settings + hyb39_m39's retrained models if H3 is kept (vs ours38b_s, §5b rule); if more than one addition to hyb39_t99g is kept, the full combination is run once and replaces hyb39_t99g + the best single addition only if it is not worse. If hyb39_t99g itself is worse than hyb39_gopt alone, ours39 is built on hyb39_gopt instead (same rule).
- Queue order changed accordingly: hyb39_m39 → hyb39_t99g → sweeps → ours36 DEV39 reference → LOCKED39 fixed baselines.

## 5e. Amendment: ours39 base = hyb39_gopt; sweeps re-based on it (written 2026-11-14 07:11 CET, after the hyb39_t99g result and before any sweep result was read)
- hyb39_t99g (top99 + optimized grasp) 118 / 180 is worse than hyb39_gopt alone (125; paired 7 / 14, p 0.19) → by §5b / §5d the combination does not replace the best single change; ours39 is built on hyb39_gopt. hyb39_top99 (116) is therefore not part of ours39.
- The sweep settings move to the new base (hyb39_go_edge3, hyb39_go_re5, hyb39_go_ch120), each compared paired with hyb39_gopt, kept under the same rule (≥ +4 of 180, no task stratum loses > 5 pp). hyb39_tg_edge3 was stopped at 55 / 180 records; those records were never read or analysed and are not reported as a result; hyb39_tg_re5 / _ch120 never ran.
- ours39 = hyb39_gopt + the kept setting (the one with the largest gain if several are kept and they act on the same mechanism; if two kept settings act on different mechanisms, their combination is run once and kept only if not worse than the best single). If none is kept, ours39 = hyb39_gopt.

## 5f. Diagnostic D3 (written 2026-11-14 07:15 CET, before it ran): is route ranking still the face-change bottleneck after grasp optimization and under randomized physics?
- hyb39_gopt_orc = hyb39_gopt with routes ranked by simulator rollout of every candidate from the saved state (PRIVILEGED: true randomized physics; Phase 3.8 D1 recipe). Run on the 56 DEV39 face-change trials (FACE39_dev_ids.txt) on the spare 11th worker; paired with hyb39_gopt on the same trials.
- Reading rule: if the oracle adds ≥ 6 of 56 face successes (Phase 3.8 D1 added 16 of 121 ≈ 13 %), ranking remains a bottleneck worth a learned-ranker phase; if it adds < 3, the face-change limit lies in proposal coverage, gate admission or execution, not ranking. Never selected as ours39; reported as an upper-bound diagnostic.

## 5g. Freeze record and a correction (written 2026-11-14 09:03 CET)
- Sweeps on hyb39_gopt: edge 123, re5 124, ch120 125 vs 125 → none kept → ours39 = hyb39_gopt (frozen in CONTROLLERS_39.json before any LOCKED39 record was read).
- Correction to §5c: "78 of 333 executed routes were cut by the cap" was a misreading; the "chunk" label also counts routes ended by success (51) or the episode budget (10); 17 reached the cap. The sweep was run as registered; its null result is consistent with the corrected count.

## 5h. Seed-1 replication of LOCKED39 (written 2026-11-14 11:59 CET, after the seed-0 H4 result, before any seed-1 job started)
- Why: H4 is met on seed 0 (+19 / 341 vs ours38b_s, +20 vs ours36, both p 0.009), but in Phase 3.8 a seed-0 gap of 12 / 360 between two controllers (p 0.021) vanished on seed 1. The controllers are stochastic (CEM sampling, route proposals); the seed changes their random streams and the settle reset seed, not the trial's start, goal, physics or grasp.
- What: ours39, ours38b_s and ours36 on the same 341 LOCKED39 trials with --seed 1 (records results/phase_3_9/eval/locked39_s1/<ctrl>), jobs interleaved across controllers so partial counts stay paired. No controller, threshold or trial changes; nothing is tuned on it.
- Reading rule: the H4 verdict stays the seed-0 verdict as pre-registered. Seed 1 is reported separately and pooled over both seeds (paired by trial-seed, exact McNemar on the 682 pairs). H4 is called *replicated* if the pooled gain is ≥ +5 pp over both baselines and the seed-1 gain over each baseline is positive; otherwise the report states that the seed-0 margin did not replicate.
- If seed 1 is incomplete when the phase is closed, its partial count (n of 341 per controller, paired subset only) is reported as PARTIAL.

## 6. Videos (diagnosis)
3 × 3 mosaic of ours39 (six seen-split panels, three test-split panels, 2/3 successes then 1/3 failures, distinct counted episodes); 2 × 3 overview (clean / contact-annotated); same-trial comparisons ours36 / ours38b / ours39; grasp gallery (each tool's G39 grasps, chosen grasp marked); same trial under different randomized physics; learned vs simulated route choice at the same state (D2-style); failure clips by failure class. 1.0×, native resolution, white separators, sidebar with goal/current orientation; copies in interesting_results/309.

## 7. Schedule (≥ 11 h; adjusted to measured progress)
1. (0–1.5 h) close Phase 3.8 (D2 → RESULTS §5.15); implement randomization plumbing, G39, FULL39; smoke and kill tests.
2. (1.5–3 h) P39 play (10 workers); in parallel nothing on GPU.
3. (3–5 h) GPU: L1, L2 retrain; CPU: DEV39 baselines (ours36, ours38b), grasp capability, ranker labels.
4. (5–8 h) DEV39 ablations H1–H3 and sweeps; ranker training.
5. (8–10 h) freeze ours39; LOCKED39 final comparison.
6. (10–12 h) videos, page, report.

## 8. Expected failure modes
Randomized mass and friction raise force-reflex and safety stops (45 N / 80 N) and object losses; scaled objects break cached hulls or world-model tables keyed by name; the grasp capability score may not predict closed-loop success (as configuration choice in Phase 3.4); the ranker overfits play-state distributions; LOCKED39 compute (≈ 3 controllers × 330 trials) limits the number of final arms.
