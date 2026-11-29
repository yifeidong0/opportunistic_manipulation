# Phase 5.4 results (measured only)

Updated: 2026-11-25 22:19 CET. Status: Gates 0–1 complete; Gate 2 (Base54 + development panels) running; A1 DAgger rounds and A2–A5 screens queued.

## A. Gate 0 — storage, layout, physics
- Cleanup: 151,035 files / 26.05 GB of Phase ≤ 4 optimizer states and raw play shards deleted from an immutable sha256 manifest; 0 failures; free disk 59 → 83 GB (`results/phase_5_4/storage/`).
- Rail layout54_v1 (sha c451c7de90719a46): 10 mm × 10 mm × 0.30 m at (0.09, 0.02) m, yaw 90°; box +x face → rail 7.0 cm at the rendered start; rail end → table edge 9 cm.

| route entry check from the canonical start (8 proposals each) | entry ok |
|---|---:|
| table pivot (tpivot) | 4 |
| rail transport (seat) | 8 |
| rail pivot (hpivot) | 0 (not seated, as expected) |
| edge transport (to_edge) | 8 |
| yaw arc | 8 |
| slide | 8 |

Seat transports with measured box–rail contact: 6 / 6.

## B. Gate 1 — collector smoke (Balanced54, seed 51, 8,004 charged ticks)

| route | valid attempts | tool contact | stable face changes | lost |
|---|---:|---:|---:|---:|
| table pivot | 27 | 27 | 1 | 0 |
| rail pivot (seat → hpivot) | 26 | 26 | 3 | 2 |
| edge flip | 7 | 7 | 2 | 0 |

Allocated group ticks: flip 3,762 / planar 3,762 (share 0.50); flip routes table 1,096 / rail 1,401 / edge 1,265; planar yaw cw 1,009 / yaw ccw 909 / short slide 939 / long slide 905. Matched siblings 114; duplicate bases skipped 0.

## C. Loss-definition audit and correction (registered 13:30, before any Phase 5.4 result)
The executor endpoint `lost` (Phase 3.8 primitives) is set when the TOOL loses contact (reasons `lost_contact`, `seat_no_support`, `ws_limit`); the box usually remains on the table. The Phase 5.2/5.3 MPC treated `endpoint in (lost, safety)` as object loss: the episode ended as a failure and every selector's cost carried 180 × p(loss) for those endpoints. Audit of every controller of the 5.2/5.3 96-root confirmation panels (read-only records):

| cause of the recorded 'lost' episodes | episodes |
|---|---:|
| robot safety abort (endpoint `safety`) | 126 |
| box physically off the table (COM moved > 12 cm vertically or beyond 0.6 m) | 111 |
| tool lost contact (endpoint `lost`) | 63 |
| total | 300 |

Phase 5.4 counts an object loss only when the settled COM moved > 12 cm vertically, crossed the table edge (y < −0.22 m) or left a 0.6 m radius; tool-contact ends and safety aborts are logged separately and do not end the episode. World models are trained on the same physical label (on the sealed set: 18 physical losses among 378 chunks). The 5.2/5.3 conclusions that compare controllers on identical rules are unaffected in direction, but their absolute loss and success counts include these terminations.

## D. Gate 2 — Base54 offline (sealed rail set, 378 chunks, 27 face changes)
| model | rot10 / rot20 / rot40 (°) | rot40 face-change chunks (°) | settled-end rotation error all / face-change (°) | support-face accuracy (settled) | same-start regret (settled, °) |
|---|---|---|---|---|---|
| no-motion | – / – / 20.5 | 97.3 | – | – | – |
| historical ensemble l1_38b (Phase 3.8, geometry inputs) | – / – / 16.6 | 85.7 | – | – | – |
| Base54 (Phase 5.2 recipe on Balanced54, physical loss labels) | see table_gate_eval.md / 18.8 | 81.8 | 23.5 / 79.8 | 0.88 | 11.2 |

Base54 v0 (same recipe, endpoint labels; superseded): rot40 18.5°, face-change 75.3° (single seeds; the difference is within seed variation and not interpreted).

## E. Gate 2 — development panels, fixed pool (roots 100–123 × 3 tasks; 14:25; partial for the full-pool simulator selector)
Success = rotation ≤ 15° (+ position ≤ 3 cm when scored; reposition also rotation ≤ 45°) after 30 hold ticks, no physical loss. Learned selectors rank the same candidates as the simulator selector at every decision; Base54 panels simulated every candidate (online regret) and recorded the frozen on-policy sets.

| task | simulator selector | Base54 | random |
|---|---|---|---|
| reorientation | 20 / 24 | 6 / 24 | 2 / 24 |
| reposition | 19 / 24 | 3 / 24 | 2 / 24 |
| repose | 8 / 24 | 2 / 24 | 0 / 24 |
| all (success) | 47 / 72 (65 %) | 11 / 72 (15 %) | 4 / 72 (6 %) |
| stable face changes | 19 / 72 | 16 / 72 | 4 / 72 |
| physical losses | 0 | 11 | 14 |
| tool-contact ends / safety aborts | 3 / 2 | 4 / 16 | 7 / 22 |
| final rotation / position error | 16.1° / 4.3 cm | 38.5° / 10.7 cm | 57.6° / 18.2 cm |
| online regret mean / median (decisions) | 0 | 17.9 / 2.8 (413) | – |

Paired (72 trials): success Base54 − simulator −50.0 pp [−62.5, −36.1] (3 / 39 / 30; p < 0.001); face change −4.2 pp [−15.3, +6.9] (p = 0.63); physical loss +15.3 pp [+8.3, +23.6] (p = 0.001). Base54 − random: success +9.7 pp [0.0, +19.4] (p = 0.09), face change +16.7 pp (p = 0.008).
Full pool, simulator selector (47 of 72 trials so far): 38 / 47; reposition 23 / 24 (goal-directed refinement slides), reorientation 15 / 19; paired with the fixed-pool simulator selector +2.1 pp (n.s.).
Reading: on the rail the fixed pool contains a successful sequence for most reorientation and reposition trials (simulator selector 83 % / 79 %), so the learned gap is a ranking / prediction gap; Base54 finds face changes about as often as the simulator selector but misses precision (rotation 38.5° vs 16.1°, position 10.7 vs 4.3 cm) and loses the box in 11 / 72 trials. Repose is limited by the pool / horizon even for the simulator selector (8 / 24).

## F. A2–A5 single-component screens — prediction and ranking (single training seed each, Balanced54 data, identical recipe; 14:35)
Frozen on-policy set = every decision of the Base54 development panels (4,321 candidates in 460 decisions; 208 candidates whose simulated settled end changes the support face), replayed with the planning-time inputs; truth = simulated settled outcome and true stage cost. Sealed = 378 offline chunks (27 face changes). Error = SO(3) geodesic between the outcome a model uses for selection (settled-end head, or the 40-tick window prediction for window models) and the settled end.

| model (component) | on-policy err, face-change cand. (°) | on-policy err, all (°) | top-1 regret mean / median | top-1 / top-3 recall | ρ | sealed settled err face / all (°) | sealed support-face acc. |
|---|---:|---:|---|---|---:|---|---:|
| Base54 (tick40, nominal, global, direct regression) | 90.6 | 15.9 | 17.6 / 2.8 | 0.25 / 0.60 | 0.37 | 79.9 / 23.5 | 0.88 |
| A2_term (+ settled-end head, scored in MPC) | 88.9 | 16.5 | 15.9 / 2.4 | 0.30 / 0.61 | 0.39 | 71.5 / 25.6 | 0.83 |
| A3_prim (primitive tokens, no nominal) | 85.3 | 16.5 | 17.4 / 3.1 | 0.26 / 0.61 | 0.37 | 81.5 / 25.2 | 0.87 |
| A3_hybrid (nominal + primitive tokens) | 89.5 | 15.8 | 16.9 / 2.4 | 0.29 / 0.59 | 0.38 | 80.0 / 22.8 | 0.88 |
| A3_hybrid_term (hybrid + settled-end head) | 85.5 | 17.2 | 16.2 / 2.6 | 0.28 / 0.60 | 0.38 | 72.3 / 25.3 | 0.83 |
| A4_full (+ local contact geometry) | 90.1 | 15.8 | 16.6 / 3.0 | 0.24 / 0.59 | 0.36 | 80.4 / 23.3 | 0.87 |
| A5_shared (mode classifier + shared decoder) | 87.7 | 17.0 | 15.2 / 3.1 | 0.27 / 0.58 | 0.34 | 71.7 / 25.7 | 0.83 |
| A5_mix (mode-specific mixture decoder) | 84.7 | 16.1 | 15.9 / 2.7 | 0.28 / 0.63 | 0.38 | 55.0 / 23.8 | 0.87 |

Against the registered bars (≥ 10 % lower on-policy face-change error, ≥ 20 % lower regret): no single component meets either bar offline; the best are A5_mix (−6.5 % face-change error) and A5_shared (−14 % regret). Every model mispredicts on-policy face changes by ≈ 85–90° — it almost never predicts the flip the simulator realises at states the controller visits — while the mixture decoder halves the sealed (play-distribution) face-change error (55° vs 80°). The deficit is specific to on-policy states, which is the A1 (on-policy data) question. Closed-loop screens (third bar) are running.

## G. Execution-protocol integrity (15:00–15:10; affects how every panel is run)
`scripts/v54/det54.py` (roots 100–102, slide / table pivot / yaw arc; `results/phase_5_4/registry/restore_determinism.json`):

| comparison of the final object pose | range over 8 primitives |
|---|---|
| restored snapshot vs restored again | 0.000 mm / 0.000° (deterministic) |
| live execution vs restored snapshot | 0.002–32.9 mm / 0.0–4.8° |

The state dict itself restores to < 4e-9; the difference comes from controller / solver internals that the restore resets (gripper drive target, solver warm start) and is amplified through contact. In the panels this mixed two execution paths: the simulator selector and every --rank-all run executed from the restored snapshot, while random and the first screens executed live. Same controller, same roots: Base54 made the same first choice in 48 / 48 roots with and without the ranking pass, but its decision sequences diverged in 47 / 48.
Registered fix (15:05): every executed primitive starts from the restored decision snapshot (`restore_canonical_v1`), exactly the state from which the candidates are simulated; the simulator selector's one-step outcome then equals the executed outcome. All closed-loop panels from 15:05 on use it; live-protocol panels are quarantined, not deleted.
Note on Phase 5.2/5.3 (read-only): their privileged simulator selector executed from the restored snapshot while the learned selectors executed live — the same mixture, in addition to the loss-definition issue of §C.

## H. DAgger round 1 data (Base54 controller, training roots 1000–1023 × 3 tasks; every pool candidate simulated + matched perturbations at high-priority states)
| task | branches | roots |
|---|---:|---:|
| reorientation | 1,666 | 24 |
| reposition | 1,318 | 24 |
| repose | 2,189 | 24 |
| total | 5,173 | 72 |
For scale: Balanced54 (3 × 40,000 ticks) gives 2,333 loadable episodes (1,660 in the training split).

## I. Closed-loop single-component screen (canonical protocol; development roots 100–123 × 3 tasks; one training seed each; 15:44)
Every controller ranks the same pool construction with the same stage cost; success / losses as registered. Δ = paired difference against Base54 over the 72 trials [bootstrap 95 % CI] (exact sign test p).

| controller | reorient | reposition | repose | all | Δ success vs Base54 | physical losses | final rot / pos |
|---|---|---|---|---|---|---:|---|
| simulator selector (privileged, fixed pool) | 20 | 19 | 8 | 47 / 72 | +45.8 pp [+31.9, +59.7] (< 0.001) | 0 | 16.1° / 4.3 cm |
| simulator selector (privileged, full pool) | 19 | 23 | 8 | 50 / 72 | +50.0 pp | 0 | 16.9° / 5.3 cm |
| Base54 | 4 | 8 | 2 | 14 / 72 | – | 13 | 40.3° / 10.8 cm |
| random | 2 | 2 | 0 | 4 / 72 | −13.9 pp [−25.0, −2.8] (0.031) | 15 | 55.7° / 21.8 cm |
| A2_term (settled-end head, scored at the settled end) | 5 | 9 | 0 | 14 / 72 | +0.0 pp (1.00) | 16 | 42.7° / 11.5 cm |
| A2_term scored at the 40-tick window | 8 | 11 | 0 | 19 / 72 | +6.9 pp [−5.6, +19.4] (0.41) | 14 | 42.9° / 9.7 cm |
| A3_prim (primitive tokens, no nominal) | 11 | 6 | 1 | 18 / 72 | +5.6 pp (0.45) | 11 | 36.7° / 12.8 cm |
| A3_hybrid (nominal + primitive tokens) | 9 | 10 | 1 | 20 / 72 | +8.3 pp [−2.8, +19.4] (0.24) | 14 | 40.5° / 8.6 cm |
| A3_hybrid_term (hybrid + settled-end head) | 11 | 11 | 0 | 22 / 72 | +11.1 pp [−1.4, +23.6] (0.15) | 11 | 35.2° / 11.9 cm |
| A4_full (+ local contact geometry) | 6 | 9 | 3 | 18 / 72 | +5.6 pp (0.29) | 8 | 46.9° / 8.6 cm |
| A5_shared | 5 | 10 | 1 | 16 / 72 | +2.8 pp (0.80) | 9 | 43.4° / 9.7 cm |
| A5_mix (mode-specific mixture) | 8 | 7 | 2 | 17 / 72 | +4.2 pp (0.58) | **3** (−13.9 pp [−23.6, −4.2], p = 0.021) | 36.1° / 9.4 cm |
| data: Uniform54 (Base54 recipe on uniform play) | 5 | 6 | 1 | 12 / 72 | −2.8 pp (0.80) | 18 | 39.9° / 9.2 cm |
| data: Graph54 (Base54 recipe on the 5.3 V12c collector) | 8 | 5 | 1 | 14 / 72 | +0.0 pp (1.00) | 11 | 42.6° / 11.0 cm |

Against the registered bars (two of: −10 % on-policy face-change error, −20 % regret, +5 pp success; ≤ +2 pp losses) no component is promoted on one seed: A3_hybrid_term meets only the success bar (+11.1 pp; on-policy face error −5.6 %, regret −8 %); A5_mix meets none of the three but is the only component that lowers physical losses significantly. Data composition (uniform / graph / balanced play) does not change closed-loop success (12–14 / 72). Next: two more training seeds of Base54, A3_hybrid_term, A3_hybrid, A5_mix and A2_term (queued) and the A6 risk-scoring variants on Base54 (running); A1 DAgger round 2 starts when A1_r1 is trained.

### F.2 On-policy flip detection (same frozen set; 208 face-change candidates of 4,321; 15:47)
Flip predicted = the predicted settled support face differs from the face at the decision; AUROC uses the mode classifier's face-change probability where a model has one (A5), else the binary prediction.

| model | flip recall | false-positive rate | AUROC | landing-face accuracy on true flips |
|---|---:|---:|---:|---:|
| Base54 | 0.038 | 0.004 | 0.52 | 0.04 |
| A2_term | 0.043 | 0.003 | 0.52 | 0.04 |
| A3_prim | 0.091 | 0.007 | 0.54 | 0.09 |
| A3_hybrid | 0.053 | 0.003 | 0.53 | 0.05 |
| A3_hybrid_term | 0.058 | 0.003 | 0.53 | 0.04 |
| A4_full | 0.048 | 0.004 | 0.52 | 0.05 |
| A5_shared | 0.087 | 0.005 | 0.73 | 0.08 |
| A5_mix | 0.207 | 0.013 | 0.73 | 0.18 |
| Uniform54 data | 0.019 | 0.004 | 0.51 | 0.01 |
| Graph54 data | 0.034 | 0.001 | 0.52 | 0.02 |

Reading: at states the controller visits, the direct-regression world models predict almost none of the face changes the simulator realises (recall 2–9 %): a squared-error regressor trained on data where flips are rare predicts the conditional mean, i.e. "no flip". Only the models with an explicit outcome-mode classifier carry ranking information about flips (AUROC 0.73), and the mixture decoder recovers a fifth of them. This identifies multimodal outcome prediction (A5) and on-policy data (A1) as the two levers worth combining.

## J. A6 — risk / uncertainty in the selection cost (Base54 model, same development trials; 16:10)
| selection cost | success | Δ vs Base54 | physical losses | face changes |
|---|---|---|---:|---:|
| Base54 (mean + 180 × predicted loss probability) | 14 / 72 | – | 13 | 14 |
| mean only (no loss term) | 14 / 72 | 0 (identical in 72 / 72 trials) | 13 | 14 |
| mean + loss + 0.5 × ensemble spread (°) | 18 / 72 | +5.6 pp [−1.4, +12.5] (p = 0.29) | 9 | 16 |
| CVaR over members (worst 40 %) + loss | 17 / 72 | +4.2 pp (p = 0.58) | 11 | 15 |
| displacement / loss guard (> 15 cm or p > 0.3 excluded) | 14 / 72 | 0 (identical; 0.02 candidates filtered per decision) | 13 | 14 |
| (for comparison) A5_mix, mixture decoder | 17 / 72 | +4.2 pp | 3 | 15 |

Loss-probability calibration on the frozen on-policy set (4,321 candidates, true physical-loss rate 0.025): Base54 mean predicted p 0.003, Brier 0.023, ECE 0.022, AUROC 0.59; A5_mix mean p 0.008, Brier 0.020, ECE 0.018, AUROC 0.91 (`results/phase_5_4/eval/loss_calibration_onpol.json`).
Reading: Base54's loss head is essentially silent at visited states, so the loss term and the guard never change a decision; only the epistemic-spread penalty helps (n.s.). Risk filtering therefore cannot work on top of a model that does not predict loss; the mixture decoder, whose mode classifier includes the loss outcome, is the only variant that reduces losses (13 → 3).

## K. A1 — DAgger-style on-policy aggregation (Base54 recipe; two aggregation rounds; 17:30)
Round 1: Base54 controller on training roots 1000–1023 × 3 tasks, every pool candidate simulated from each decision snapshot + matched perturbations at high-priority states → 5,173 branches. Round 2: WM1 (= A1_r1) controller on roots 1024–1047 × 3 → second store. Variants trained on Balanced54 (1,660 training episodes) + the stores: full count (A1_r2, all branches), selected-only (executed choices), selected + random sibling, matched subsampled to the original count (1,660). Evaluated on the frozen on-policy set (development roots, never in DAgger) and closed loop on the development trials.

| model | training episodes (on-policy / play) | on-policy face-change err (°) | top-1 regret mean / median | top-1 recall | flip recall | closed-loop success | physical losses | Δ success vs Base54 |
|---|---|---:|---|---:|---:|---|---:|---|
| Base54 | 1,660 (0 / 1,660) | 90.6 | 17.6 / 2.8 | 0.25 | 0.038 | 14 / 72 | 13 | – |
| A1_r1 (round 1, full) | 4,961 (3,301 / 1,660) | 90.1 | 16.4 / 2.4 | 0.28 | 0.014 | 13 / 72 | 10 | −1.4 pp (p = 1.00) |
| A1_r2 (rounds 1–2, full count) | 8,344 (6,684 / 1,660) | 88.6 | 18.3 / 2.8 | 0.27 | 0.024 | 15 / 72 | 9 | +1.4 pp (p = 1.00) |
| A1_selected | 2,215 (555 / 1,660) | 90.9 | 17.0 / 2.4 | 0.28 | 0.034 | 14 / 72 | 2 | 0.0 pp (p = 1.00) |
| A1_random | 2,697 (1,037 / 1,660) | 89.4 | 18.3 / 2.4 | 0.27 | 0.034 | 12 / 72 | 5 | −2.8 pp (p = 0.79) |
| A1_matchedcount | 1,660 (1,321 / 339) | 93.1 | 17.0 / 2.7 | 0.29 | 0.005 | 15 / 72 | 9 | +1.4 pp (p = 1.00) |

Gate 3 rule (proceed only if on-policy prediction or ranking improves without more losses): not met. With the direct-regression ensemble, adding up to 4× more on-policy branches — including the simulator-best and matched counterfactuals at the very states the controller visits — leaves the on-policy face-change error, regret, flip recall and closed-loop success unchanged. The bottleneck is not the play-to-MPC distribution shift for this model class; it is the unimodal regression of a multimodal outcome (§F.2).

## L. Combined candidates — on-policy data with stronger decoders (one seed; 17:50)
Trained on Balanced54 + both DAgger stores (8,344 training episodes), same recipe and budget.

| model | on-policy face-change err (°) | top-1 regret | top-1 recall | flip recall / AUROC | closed-loop success | physical losses | Δ success vs Base54 |
|---|---:|---:|---:|---|---|---:|---|
| Base54 | 90.6 | 17.6 | 0.25 | 0.04 / 0.52 | 14 / 72 | 13 | – |
| A5_mix (play data only, 3 seeds) | 84.7 (seed 0) | 15.9 | 0.28 | 0.21 / 0.73 | 15.7 ± 3.0 | 5.7 ± 1.3 | +0.9 pp (pooled, p = 0.88) |
| F_mix_A1 = on-policy data + mixture decoder | **75.3 (−17 %)** | 15.2 (−14 %) | 0.30 | **0.36** / 0.72 | 16 / 72 | 11 | +2.8 pp (p = 0.83) |
| F_mix_hybrid_A1 = + hybrid tokens | 77.0 (−15 %) | 15.9 | 0.29 | 0.34 / 0.73 | 12 / 72 | 9 | −2.8 pp (p = 0.82) |
| F_hybrid_term_A1 = on-policy + hybrid tokens + settled-end head | 82.4 (−9 %) | 14.4 (−18 %) | 0.28 | 0.10 / 0.55 | 19 / 72 | 8 | +6.9 pp (p = 0.44) |

Reading: on-policy data helps prediction only together with a multimodal decoder — the mixture trained on the aggregated data recovers 36 % of on-policy flips (Base54 4 %, mixture on play data 21 %, regression on the aggregated data 2 %) and is the first model to meet a registered prediction bar (−17 % on-policy face-change error). The interaction is not reflected in closed-loop success on one seed (16 / 72). Two further seeds of F_mix_A1 and F_hybrid_term_A1 are training before Full54 is frozen.

## M. Oracle-gap waterfall (development, paired with the privileged simulator selector on the same trial; `scripts/v54/waterfall54.py`; 18:00)
| category (72 paired development trials) | Base54 | A5_mix | A3_hybrid_term | F_mix_A1 | F_hybrid_term_A1 | random |
|---|---:|---:|---:|---:|---:|---:|
| success | 14 | 17 | 22 | 16 | 19 | 4 |
| ranking gap: precision (goal face reached, rot > 15° or pos > 3 cm) | 22 | 28 | 20 | 28 | 20 | 26 |
| ranking gap: physical loss | 10 | 2 | 6 | 5 | 6 | 7 |
| ranking gap: wrong final support face | 6 | 5 | 3 | 1 | 5 | 10 |
| fixed-pool coverage (only the full-pool simulator selector succeeds) | 6 | 6 | 7 | 8 | 9 | 10 |
| beyond the one-step simulator selector (both pools fail) | 14 | 14 | 14 | 14 | 13 | 15 |

Reading: about a third of the learned controller's trials fail although the one-step simulator selector succeeds on the same trial with the same pool, and the largest part of that ranking gap is PRECISION (22 / 72 for Base54): the goal support face is reached (or none is needed) but the final rotation or position misses the 15° / 3 cm thresholds — consistent with on-policy errors of the learned models for non-flip outcomes (≈ 16° and 4.7 cm per primitive) that are as large as the thresholds themselves. Physical losses (10 / 72) are the second ranking-gap component and are removed by the mixture decoder (2 / 72) — those trials move into the precision category. Wrong final faces are a small component (1–6 / 72). Pool coverage (6–10 / 72) and the greedy one-step horizon (13–15 / 72; both simulator pools fail) bound what any learned ranker can reach with this pool: ≈ 47–53 / 72.

## N. Freeze of the confirmation configuration (2026-11-25 19:12, before any confirmation table was inspected)
Three-seed development evidence (72 trials per seed; pooled paired difference vs Base54 seed-matched; cluster bootstrap):

| controller | success per seed | mean ± SE | losses mean ± SE | pooled Δ success | pooled Δ losses |
|---|---|---|---|---|---|
| Base54 | 14 / 16 / 15 | 15.0 ± 0.6 | 11.7 ± 1.9 | – | – |
| F_hybrid_term_A1 (on-policy data + hybrid tokens + settled-end head) | 19 / 22 / 22 | 21.0 ± 1.0 | 8.7 ± 0.7 | +8.3 pp [−2.8, +19.4] (p = 0.050) | −4.2 pp (p = 0.24) |
| F_mix_A1 (on-policy data + mixture decoder) | 16 / 15 / 15 | 15.3 ± 0.3 | 7.0 ± 2.1 | +0.5 pp (p = 1.00) | −6.5 pp [−13.4, +0.5] (p = 0.044) |
| A5_mix (mixture, play data) | 17 / 10 / 20 | 15.7 ± 3.0 | 5.7 ± 1.3 | +0.9 pp (p = 0.88) | −8.3 pp [−16.2, −0.5] (p = 0.011) |
| A3_hybrid_term | 22 / 16 / 17 | 18.3 ± 1.9 | 10.3 ± 0.7 | +4.6 pp (p = 0.26) | −1.9 pp |
| A3_hybrid | 20 / 17 / 16 | 17.7 ± 1.2 | 10.3 ± 1.9 | +3.7 pp (p = 0.32) | −1.9 pp |
| A2_term | 14 / 19 / 14 | 15.7 ± 1.7 | 7.7 ± 4.2 | +4.5 pp (p = 0.33) | −3.4 pp |

Full pool, one seed: Base54 23 / 72 (reposition 15 / 24; +12.5 pp vs its fixed pool, p = 0.064), F_hybrid_term_A1 21 / 72, F_mix_A1 25 / 72 (losses 9); simulator selector 50 / 72.

Frozen (registered here):
- **Full54** = F_hybrid_term_A1, seed-0 model (`results/phase_5_4/wm/models/F_hybrid_term_A1`): Ens54 5 × 512 × 3, settled-end head scored in MPC, nominal commands + primitive tokens, no contact geometry, direct regression, trained on Balanced54 + the two DAgger stores (8,344 training episodes); risk = default loss term. It is the only stack whose three seeds all exceed every Base54 seed. It does NOT satisfy the registered two-of-three promotion rule (success +8.3 pp met; on-policy regret −18 % and on-policy face-change error −9 % narrowly missed), and no single component satisfied it either — the confirmation is therefore a test of the best development stack, not of a promoted cumulative construction.
- **Architecture control** = F_mix_A1 (same data, mixture decoder instead of direct regression with a settled-end head).
- Confirmation (sealed roots 200–295 × 3 tasks, --log): fixed pool — Base54, Full54, F_mix_A1, random, simulator selector; full pool — Full54, Base54, simulator selector. The A5 x0-DiT (play data) is reported on the development panel only (11 s per decision on CPU).

## O. Data-size study — offline and on-policy prediction (nested, lineage- and stratum-preserving subsets; one training seed per point; 19:13; closed-loop points pending)
Subsets keep whole sibling groups and the flip / planar strata in fixed hash order (each smaller set is contained in the larger). The first DS models (16:40) were invalid copies of Base54 (sampler bug, RUN_LOG 16:40); these are the retrained ones.

| model | fraction | training episodes | sealed settled rot err all / face (°) | on-policy face-change err (°) | on-policy regret | on-policy flip recall | sealed rot40 all / face (°) |
|---|---:|---:|---|---:|---:|---:|---|
| Base54 recipe, balanced play | 0.125 | 214 | 27.1 / 86.6 | 95.8 | 20.8 | 0.000 | 22.1 / 91.7 |
| | 0.25 | 408 | 24.9 / 79.8 | 88.2 | 16.8 | 0.067 | 20.7 / 74.2 |
| | 0.5 | 842 | 23.3 / 77.9 | 91.6 | 18.9 | 0.038 | 18.6 / 70.5 |
| | 1.0 (Base54) | 1,660 | 23.5 / 79.8 | 90.6 | 17.6 | 0.038 | 18.8 / 81.8 |
| mixture decoder, play + on-policy data | 0.125 | 1,052 | 24.0 / 83.0 | 98.3 | 15.4 | 0.000 | 19.4 / 85.4 |
| | 0.25 | 2,153 | 30.4 / 87.4 | 92.1 | 14.8 | 0.106 | 20.8 / 88.2 |
| | 0.5 | 4,249 | 26.0 / 79.5 | 77.6 | 16.3 | 0.346 | 19.8 / 79.2 |
| | 1.0 (F_mix_A1) | 8,344 | 27.6 / 61.3 | 75.3 | 15.2 | 0.361 | 19.4 / 77.0 |

Reading (offline): the direct-regression recipe stops improving at ≈ 400 training episodes on every metric — its remaining error is representation-limited, not data-limited. The mixture decoder's on-policy flip prediction is data-limited up to ≈ 4,000 episodes (flip recall 0 → 0.35, face-change error 98° → 78°) and then saturates. Single seeds; differences of a few degrees between neighbouring points are within seed variation.

Closed-loop (development, 72 trials, one seed per point):

| model | fraction | training episodes | training ticks | success | physical losses | face changes |
|---|---:|---:|---:|---|---:|---:|
| balanced play, regression (DS_f0125) | 0.125 | 214 | 9,666 | 12 / 72 | 19 | 12 |
| balanced play, regression (DS_f025) | 0.25 | 408 | 20,003 | 16 / 72 | 12 | 13 |
| balanced play, regression (DS_f05) | 0.5 | 842 | 42,260 | 14 / 72 | 11 | 14 |
| balanced play, regression (Base54) | 1.0 | 1,660 | 81,974 | 14 / 72 | 13 | 14 |
| play + on-policy, mixture (DSF_f0125) | 0.125 | 1,052 | 43,013 | 12 / 72 | 11 | 12 |
| play + on-policy, mixture (DSF_f025) | 0.25 | 2,153 | 91,875 | 14 / 72 | 11 | 13 |
| play + on-policy, mixture (DSF_f05) | 0.5 | 4,249 | 185,586 | 14 / 72 | 8 | 13 |
| play + on-policy, mixture (F_mix_A1) | 1.0 | 8,344 | 361,192 | 16 / 72 | 11 | 15 |

Reading (closed loop): success shows no monotone trend with data in either family over an 8× range (regression on balanced play 12 / 16 / 14 / 14 of 72 at 0.125 / 0.25 / 0.5 / 1×; mixture on play + on-policy data 12 / 14 / 14 / 16 of 72); with seed-to-seed variation of ±1 to ±4 successes, none of the differences between sizes is interpretable. Prediction quality (offline, on-policy) improves with data only for the mixture's flip prediction; the closed-loop bottleneck (precision, §M) is not data-limited at these sizes.

## P. Sealed three-task confirmation — fixed pool (roots 200–295 × 3 tasks; 288 paired trials per controller; configuration frozen at 19:12 before inspection; tabulated 20:48; `results/phase_5_4/mpc/confirm96/table54_fixed.md`)
| controller | reorientation | reposition | repose | all (success) | rot ≤ 15° | position ok | stable face changes | physical losses | safety aborts | final rot / pos |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| simulator selector (privileged) | 74 / 96 | 70 / 96 | 14 / 96 | **158 / 288 (55 %)** | 208 | 179 | 82 | 2 | 13 | 15.2° / 5.6 cm |
| Full54 (frozen stack) | 39 / 96 | 31 / 96 | 4 / 96 | 74 / 288 (26 %) | 105 | 128 | 72 | 30 | 48 | 35.1° / 9.5 cm |
| F_mix_A1 (architecture control: mixture decoder, same data) | 36 / 96 | 38 / 96 | 6 / 96 | 80 / 288 (28 %) | 96 | 139 | 54 | 27 | 42 | 40.9° / 9.7 cm |
| Base54 | 32 / 96 | 31 / 96 | 2 / 96 | 65 / 288 (23 %) | 102 | 119 | 53 | 40 | 71 | 37.1° / 11.4 cm |
| random | 8 / 96 | 3 / 96 | 0 / 96 | 11 / 288 (4 %) | 43 | 78 | 45 | 67 | 81 | 60.5° / 19.6 cm |

Paired contrasts (288 trials; bootstrap 95 % interval; exact sign test on discordant pairs):
- Full54 − Base54: success +3.1 pp [−2.8, +9.0] (42 / 33; p = 0.36); stable face change +6.6 pp [+2.1, +11.5] (p = 0.011); physical loss −3.5 pp [−8.0, +1.4] (p = 0.20).
- F_mix_A1 − Base54: success +5.2 pp [−0.7, +11.1] (46 / 31; p = 0.11); physical loss −4.5 pp [−9.4, +0.3] (p = 0.098).
- Full54 − simulator selector: success −29.2 pp [−36.1, −22.6] (p < 0.001); face change −3.5 pp [−8.0, +1.0] (p = 0.17); loss +9.7 pp. F_mix_A1 − simulator: −27.1 pp [−33.3, −20.8]. Base54 − simulator: −32.3 pp [−38.9, −25.7].
- Base54 − random: +18.8 pp [+13.9, +23.6] (p < 0.001).

Reading: on untouched roots, the frozen Phase 5.4 stack does not significantly improve task success over the Phase 5.2-recipe world model (+3.1 pp, n.s.; its development advantage of +8.3 pp over three seeds shrank — selection on 72 development trials overestimated it), although it reaches the goal support face more often (face changes 72 vs 53, p = 0.011). The mixture-decoder control is the best learned selector numerically (80 / 288) with fewer losses. No learned controller approaches the parity criterion (within 5 pp of the simulator selector): the gap remains 27–32 pp, concentrated in precision and physical losses (the simulator selector loses the box in 2 / 288 trials, learned selectors in 27–40).

## Q. Sealed confirmation — full pool, and the oracle-gap waterfall on the sealed roots (22:19; `results/phase_5_4/mpc/confirm96/table54.md`)
Full pool = fixed pool + edge flips while a face change is needed + goal-directed yaw arcs and slides once no face change is needed (registered in PLAN_54 §6). Same 288 trials.

| controller | reorientation | reposition | repose | all (success) | stable face changes | physical losses | final rot / pos |
|---|---|---|---|---|---:|---:|---|
| simulator selector, full pool (privileged) | 80 / 96 | 93 / 96 | 35 / 96 | **208 / 288 (72 %)** | 78 | 4 | 13.2° / 4.0 cm |
| simulator selector, fixed pool (privileged) | 74 / 96 | 70 / 96 | 14 / 96 | 158 / 288 (55 %) | 82 | 2 | 15.2° / 5.6 cm |
| Full54, full pool | 45 / 96 | 55 / 96 | 8 / 96 | **108 / 288 (38 %)** | 69 | 41 | 29.6° / 7.7 cm |
| Base54, full pool | 34 / 96 | 46 / 96 | 7 / 96 | 87 / 288 (30 %) | 50 | 37 | 33.0° / 9.5 cm |
| Full54, fixed pool | 39 / 96 | 31 / 96 | 4 / 96 | 74 / 288 (26 %) | 72 | 30 | 35.1° / 9.5 cm |
| Base54, fixed pool | 32 / 96 | 31 / 96 | 2 / 96 | 65 / 288 (23 %) | 53 | 40 | 37.1° / 11.4 cm |

Paired contrasts (288 trials):
- Full54 − Base54, full pool: success +7.3 pp [+0.7, +13.9] (60 / 39; p = 0.044); stable face change +6.6 pp [+1.7, +11.5] (p = 0.014); physical loss +1.4 pp (p = 0.70).
- Full pool − fixed pool: Full54 +11.8 pp (67 / 33; p = 0.001); Base54 +7.6 pp (52 / 30; p = 0.020); simulator selector +17.4 pp [+11.8, +23.3] (p < 0.001).
- Full54 − simulator selector, full pool: success −34.7 pp [−41.3, −28.1] (p < 0.001); physical loss +12.8 pp (p < 0.001); stable face change −3.1 pp (p = 0.20).

Oracle-gap waterfall of the fixed-pool learned controllers on the sealed roots (each trial classified against the simulator selectors on the same trial):

| category (288 sealed trials, fixed pool) | Base54 | Full54 | F_mix_A1 | random |
|---|---:|---:|---:|---:|
| success | 65 | 74 | 80 | 11 |
| precision miss (simulator selector succeeded; goal face reached, rot > 15° or pos > 3 cm) | 72 | 76 | 62 | 84 |
| physical loss (simulator selector succeeded) | 18 | 15 | 9 | 28 |
| wrong final support face (simulator selector succeeded) | 19 | 12 | 21 | 36 |
| fixed-pool coverage (only the full-pool simulator selector succeeds) | 53 | 53 | 54 | 64 |
| beyond the one-step simulator selector (both pools fail) | 61 | 58 | 62 | 65 |

Reading: the confirmation reproduces the development picture. The deployable full pool (goal-directed refinement candidates) helps every selector, and only there does the frozen stack beat Base54 significantly (+7.3 pp). The remaining learned-versus-simulator gap (−35 pp on the full pool) is dominated by precision misses (62–76 of 288) and physical losses (9–18 of 288 where the simulator selector succeeded; 37–41 overall vs 4); wrong final faces are a smaller share (12–21). About a fifth of the trials (58–62) fail even for both simulator selectors (pool coverage and the greedy one-step horizon).

## R. Development diagnostics completed after the confirmation (23:12)
- **Two-step simulator lookahead** (privileged, full pool; shortlist the 3 best first macros by simulated settled cost, simulate a fresh pool from each end state, value = best of the two steps; development roots 100–111 × 3 tasks): 27 / 36 vs the one-step simulator selector's 22 / 36 on the same roots (+13.9 pp; 7 wins / 2 losses; p = 0.18) — reorientation 11 vs 9, reposition 11 vs 11, repose 5 vs 2 of 12; no physical loss in either. The greedy one-step horizon explains part of the simulator selector's own repose failures (§Q: 35 / 96), not of the learned-selector gap.
- **A5 x0-DiT** (Phase 5 recipe, 6,000 steps, play data, 8 sampled futures per candidate): 15 / 72 development successes (reorientation 6, reposition 9, repose 0), 10 physical losses, 16.4 s per decision on the CPU; vs Base54 +1.4 pp (8 / 7; p = 1.00). The DiT architecture control is level with the ensemble and two orders of magnitude slower.
