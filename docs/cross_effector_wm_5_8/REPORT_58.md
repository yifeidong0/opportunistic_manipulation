# Phase 5.8 report: per-tick world model, hybrid planner and geometry inputs before Phase 6

Updated: 2026-11-28 00:25 CET. Status: **final (Gates A, B and C complete; decision in DECISION_58.md); videos rendering**. Plan: EXECUTION_58.md. Decisions with
timestamps: DECISIONS_58.md (I1-I22). Chronology: RUN_LOG_58.md. Nothing is committed (user rule); the code state is the working tree of branch
nov_5_contact_graph_2_13 on top of commit 4e6b0a41, snapshotted in results/phase_5_8/manifests/snapshot58.json.

## 0. Answer in brief

Phase 5.8 asked which predictor the Phase 6 study should plan with: the primitive **outcome model** used so far (O: one network maps the
pre-action state and a candidate primitive to the settled end state), a **per-tick world model** (L1: predicts object and tool motion and the
contact mode of three contact pairs at every 0.1 s control tick, rolled out to the predicted end of the primitive), or a **hybrid** (H: the L1
rollout screens candidates for contact viability, the outcome model ranks the survivors). Each predictor was trained as an MLP ensemble and as a
diffusion transformer (DiT) of matched size, and four geometry inputs were tested on other tool–object combinations.

- **Data-matched, the per-tick world model plans better than the outcome model.** On 72 fresh confirmation trials (Gate C), L1-MLP succeeded
  in 56 and O-MLP in 46 (+13.9 pp, root-bootstrap 95 % interval [+1.4, +26.4] pp, discordant 16 / 6, exact sign test p = 0.053). Both were
  trained on the identical 17 020 candidates. Offline, L1 is not better at ranking than O (regret 9.8 vs 10.3 deg, top-1 0.69 vs 0.69) and
  is worse at detecting face changes (AUROC 0.66 vs 0.85), so the closed-loop gain is not explained by these offline ranking metrics.
- **No learned arm beat the Phase 5.7 reference.** The reference (outcome MLP trained on all 90 206 collected candidates, C_all) succeeded in
  60/72. L1-MLP and O-DiT each reached 56/72 (-5.6 pp, [-15.3, +5.6] and [-16.7, +5.6]); L1-MLP misses the non-regression rule by one trial
  (4 below the reference, limit 3) and by repose (13 vs 16 of 24, -12.5 pp, limit 10 pp). The hybrid finalist H-DiT reached 53/72
  (-9.7 pp, [-20.8, +1.4]; 6 lost) and did not improve on the outcome DiT it filters (53 vs 56, discordant 1 / 4).
- **Decision (DECISION_58.md): Phase 6 plans with the outcome model.** By the plan's rule, no per-tick or hybrid arm passed, so L1 is
  recorded as an unvalidated hypothesis and kept as a diagnostic arm. The DiT outcome model (no geometry) is the Phase 6 candidate, because at
  matched data it beat the outcome MLP on fresh trials (56 vs 46, +13.9 pp, [+2.8, +25.0], p = 0.021) and on the held-out combination; it
  must first be compared with the reference recipe at equal data, and it needs GPU inference.
- **Geometry inputs did not help.** With no geometry (G0), a global shape vector (G1), PointNet embeddings of object, tool and rail (G2) or
  PointNet plus a local contact patch (G3), closed-loop success on three training combinations stayed within [-3.7, +0.9] pp of G0 for both
  families (108 trials per arm), and the selected levels did not beat G0 on the held-out wood block + flat screwdriver (MLP G3 19/36 vs G0
  18/36). Only MLP G2 passed the offline transfer gate (held-out regret -19 %).
- **The DiT outcome model transfers to a new tool–object combination much better than the MLP.** On the held-out combination, O-DiT (G0)
  succeeded in 26/36 vs O-MLP 18/36 (discordant 10 / 2, p = 0.039); offline face-change AUROC 0.82 vs 0.44. On the training combinations the
  difference is smaller (81 vs 74 of 108, p = 0.14).
- **The DiT costs latency.** On one CPU thread per trial the DiT arms need 10-22 s per decision (O-DiT, L1-DiT, H-DiT, under the shared load
  of this run) against 0.05-1.1 s for the MLP arms; this exceeds one primitive's duration (2-4 s) and is reported as a CPU limitation.

## 1. Question, systems and splits

| Item | Setting |
|---|---|
| Gate A system | wood block (YCB 036) + Phillips screwdriver (YCB 043) held in grasp g0, 10 mm rail fixture, table; the Phase 5.5-5.7 reference system |
| Gate A data | ga58.pt: 19 079 candidate primitives simulated by the privileged teacher in Phase 5.5 (130 roots), each logged per 0.1 s tick (551 621 ticks); 17 020 training / 2 059 validation (root % 8 == 7) |
| Gate B systems | training c foam brick + Phillips, d ink box + large marker, e cosmetics box + adjustable wrench; held-out a wood block + flat screwdriver (object and tool in none of c, d, e); same rail |
| Gate B data | 7 424 training candidates per combination (equalised by root order); validation 1 349 / 1 106 / 1 007; held-out a 3 349 |
| Controller | Ours 5.6 unchanged in every arm: reachability check, refinement candidates, tolerance-aware hinge cost, 2x candidate pool, measured stop, 24 decisions; only the predictor differs |
| Root suites (frozen 20:23 before any closed-loop run) | smoke58 roots 696-707 x 3 tasks (36 trials, development); gbcl58 roots 708-719 x 3 tasks per combination (Gate B); conf58 roots 672-695 x 3 tasks (72 trials, Gate C, run once) |
| Tasks | reorientation (goal orientation only), repositioning (planar position), repose (position and orientation); face-change goals reported separately |

Leakage check (scripts/v58/leak58.py, analysis/leak58.json): no training root in a validation split or evaluation suite, unique scene seeds,
no clash with any recorded Phase 5 seed.

## 2. Predictors

All predictors see only planning-time information: the pre-action object state, the candidate primitive's descriptor and parameters, the
40-tick nominal command it would execute (I6) and the decision history. None sees the realised executed action or the simulator state after
the decision.

| Predictor | Output | Architecture (parameters) | How it scores a candidate |
|---|---|---|---|
| O-MLP | settled end pose, landing face, loss probability | 3-member MLP ensemble, C_all recipe (2.76 M) | members as equally weighted outcome modes -> goal cost |
| O-DiT | same | conditional DiT, 8 DDIM samples x 10 steps (2.89 M) | samples as outcome modes |
| L1-MLP | per tick: object pose / twist change, TCP pose / twist change, 8-way contact mode of (tool, table, rail), loss, end-of-primitive | 3-member MLP ensemble (2.31 M) | rolled out from the planning-time start state (I10) until the cumulative end probability exceeds 0.5 (I9), state clamped to mean +- 8 sd; end states as outcome modes |
| L1-DiT | same | DiT per tick, 2 samples x 2 DDIM steps (2.90 M) | same rollout |
| H-MLP / H-DiT | O ranking + L1 screen | L1 and O of the same family | a candidate is gated (loss probability set to 1) when fewer than half of the L1 members predict tool contact, L1 predicts loss, or the L1 end-rotation spread exceeds its validation 95th percentile (I12) |
| Reference (Ref_Call) | as O-MLP | C_all: O-MLP recipe trained on all 90 206 Phase 5.5 candidates | Phase 5.7 configuration |

O-MLP and O-DiT are trained on exactly the L1 training candidates, so O vs L1 is a data-matched comparison; the reference uses 5.3x more data.
Geometry levels (Gate B, I15): G0 none; G1 6-d global vector (hull extents, mass, tool reach, grasp width); G2 PointNet embeddings (32-d each) of
object (256 points), held tool + fingers (256) and rail (128); G3 = G2 + a per-candidate patch of 16 object points around the contact point and
16 support points plus contact normal and push tangent. The DiT receives one token per geometry part, the MLP concatenates them. Parameter
growth G0 -> G3: MLP +11 %, DiT +2 %.

Rollout fixes found on the validation split before any closed-loop run: the learned per-tick end event rarely exceeded 0.5, so rollouts ran
to the cap (predicted median 68 vs true 20 ticks); the cumulative rule gives 29 ticks and lowers regret 8.6 -> 7.1 deg (I9). Training L1 also
on planning-time start transitions (I11) made both families worse (MLP regret 9.8 -> 16.3, DiT 10.3 -> 12.5) and was not used.

## 3. Gate A offline: held-out validation candidates

![Gate A offline](../../results/phase_5_8/figures/fig_gateA_offline.png)

*Ranking metrics on the 2 059 validation candidates (196 decision groups) under the deployable start state. Regret = goal-cost difference between
the candidate a predictor ranks first and the best simulated candidate. O-DiT values come from the gate-calibration run on the same
candidates (8 samples x 10 steps).*

| Predictor | Regret mean (deg) | Top-1 recall | Spearman | Face-change AUROC | Face-change recall | Loss Brier |
|---|---|---|---|---|---|---|
| O-MLP | 10.33 | 0.694 | 0.449 | 0.848 | 0.44 | 0.013 |
| O-DiT | 11.55 | 0.622 | 0.462 | 0.840 | 0.55 | 0.013 |
| L1-MLP | 9.76 | 0.689 | 0.414 | 0.658 | 0.06 | 0.067 |
| L1-DiT (2 x 2) | 10.29 | 0.684 | 0.432 | 0.627 | 0.06 | 0.029 |
| H-MLP | 12.24 | 0.684 | 0.384 | 0.848 | 0.44 | 0.136 |
| H-DiT | 11.38 | 0.648 | 0.462 | 0.840 | 0.55 | 0.086 |
| L1-MLP, teacher start state (upper bound, not deployable) | 7.10 | 0.750 | 0.505 | 0.706 | 0.18 | 0.068 |

Per-tick accuracy (validation ticks): one-step error 0.11 cm / 0.59 deg for both L1 families against 0.21 cm / 0.76 deg for a no-motion
predictor; 40-tick free-running error (deployable start) mean 3.7 cm / 13.1 deg (MLP) and 3.6 cm / 12.9 deg (DiT) against 5.4 cm / 14.2 deg for
a no-motion predictor (medians 2.2 cm / 7.0 deg and 2.1 cm / 6.2 deg): position improves, rotation barely. Tool-contact mode macro-F1 0.55 (MLP) and 0.54 (DiT); contact changes are detected with recall 0.72 / 0.83
but labelled correctly in 0.60 of DiT changes. The hybrid gate removes 14 % (MLP) / 8.5 % (DiT) of candidates; gated candidates are truly
contact-free in 9.7 % vs 3.2 % of ungated ones and truly lost in 7.4 % vs 0.6 % (DiT). The gate's p_lost = 1 is a hard veto, not a
calibrated probability, which is why the hybrid's Brier score rises.

![Contact modes](../../results/phase_5_8/figures/fig_modes.png)

*Tool-contact mode confusion of the per-tick models, rows = simulated label, normalised. Sticking, sliding, release and the labeller's
"unknown" class are confused with each other; pivoting never occurs for the tool pair in this data.*

## 4. Gate A closed-loop smoke (development roots, 36 trials per arm)

| Arm | Success | Reorient | Reposition | Repose | Lost | vs Ref_Call (pp, 95 % CI) | Latency per decision (s) |
|---|---|---|---|---|---|---|---|
| Ref_Call | 28/36 | 10/12 | 12/12 | 6/12 | 3 | - | 0.05 |
| O-MLP | 24/36 | 9/12 | 11/12 | 4/12 | 5 | -11.1 [-27.8, +8.3] | 0.05 |
| O-DiT | 26/36 | 9/12 | 12/12 | 5/12 | 5 | -5.6 [-16.7, +5.6] | 10.0 |
| L1-MLP | 26/36 | 10/12 | 12/12 | 4/12 | 3 | -5.6 [-19.4, +5.6] | 1.1 |
| L1-DiT | 24/36 | 9/12 | 11/12 | 4/12 | 8 | -11.1 [-22.2, 0.0] | 13.0 |
| H-MLP | 24/36 | 8/12 | 11/12 | 5/12 | 3 | -11.1 [-27.8, +8.3] | 1.0 |
| H-DiT | 25/36 | 9/12 | 12/12 | 4/12 | 4 | -8.3 [-16.7, 0.0] | 21.8 |

Gate A pass / fail checks (EXECUTION_58):
- **Frames, tensors and units agree with the executor: pass.** For the selected candidate of every executed decision, the predicted goal
  rotation error after the primitive differs from the measured one by a median of 2.8-5.6 deg across arms (5.6-14 % of decisions > 45 deg); a frame or unit error would give systematic errors of tens of degrees.
- **Deterministic rollouts: pass** (fixed-seed CPU test of both families, RUN_LOG 20:21).
- **L1 converts to the same cost interface: pass.** L1 end states enter the unchanged controller as outcome modes (scripts/v58/pred58.py).
- **No train / test leakage: pass** (analysis/leak58.json).
- **Latency within one decision interval: MLP arms pass (<= 1.1 s); DiT arms fail on CPU** (10-22 s mean, up to 57 s, under the shared load of
  this run; L1-DiT 8.8 s per decision for 30 candidates on an idle thread). Reported as a CPU limitation (I17); a GPU or fewer DDIM steps would be
  needed for real-time use.

## 5. Gate B: geometry inputs (other tool–object combinations)

![Gate B](../../results/phase_5_8/figures/fig_gateB.png)

*Left: offline ranking regret on all 3 349 candidates of the held-out combination a. Middle: closed-loop success on the three training
combinations (gbcl58 roots 708-719 x 3 tasks x 3 combinations). Right: closed-loop success on the held-out combination for the levels selected
before it was run.*

Offline transfer gate (frozen before training, I16: held-out regret >= 10 % lower than the same family's G0, face AUROC not lower by > 0.02,
pooled in-domain validation regret not > 10 % higher):

| Family | Level | Held-out regret | vs G0 | Held-out face AUROC | Pooled in-domain regret | Gate |
|---|---|---|---|---|---|---|
| MLP | G0 | 20.57 | - | 0.443 | 10.80 | - |
| MLP | G1 | 22.26 | +8.2 % | 0.454 | 12.20 | fail |
| MLP | G2 | 16.67 | -19.0 % | 0.457 | 10.67 | **pass** |
| MLP | G3 | 20.87 | +1.4 % | 0.431 | 10.93 | fail |
| DiT | G0 | 10.83 | - | 0.823 | 7.71 | - |
| DiT | G1 | 12.67 | +17.0 % | 0.664 | 7.80 | fail |
| DiT | G2 | 15.01 | +38.7 % | 0.835 | 7.82 | fail |
| DiT | G3 | 15.00 | +38.5 % | 0.733 | 8.30 | fail |

Closed loop (analysis/gateB_closed.md, gateB_closed_a.md; paired against the same family's G0):

| Family | Level | c / d / e (108) | vs G0 (pp, 95 % CI) | Held-out a (36) | Lost on a |
|---|---|---|---|---|---|
| MLP | G0 | 74 | - | 18 | 8 |
| MLP | G1 | 72 | -1.9 [-8.3, +4.6] | not run | |
| MLP | G2 | 73 | -0.9 [-8.3, +6.5] | 17 (secondary) | 8 |
| MLP | G3 (selected) | 75 | +0.9 [-5.6, +8.3] | 19 | 6 |
| DiT | G0 (selected) | 81 | - | 26 | 2 |
| DiT | G1 | 79 | -1.9 [-8.3, +4.6] | not run | |
| DiT | G2 | 81 | 0.0 [-7.4, +8.3] | not run | |
| DiT | G3 | 77 | -3.7 [-11.1, +3.7] | not run | |

The frozen selection rule (success, then fewer losses, then offline held-out regret) picked MLP G3 by one trial over G0 despite 13 vs 3 losses
in domain; on the held-out combination it is level with G0 (19 vs 18, discordant 5 / 4). Geometry conditioning is therefore not supported at
this data scale (7 424 candidates per combination, three training combinations). The large family difference on the held-out combination
(DiT G0 26 vs MLP G0 18 of 36) was not a pre-declared test and is reported as exploratory.

## 6. Gate C: fresh confirmation (conf58, 72 trials, run once)

Finalists frozen on smoke58 before any conf58 record was read (I20, I22): L1-MLP (better L1-only arm) and H-DiT (better hybrid arm).

| Arm | Success | Reorient | Reposition | Repose | Face-change goals | Lost | vs Ref_Call (pp, 95 % CI; discordant; p) |
|---|---|---|---|---|---|---|---|
| Ref_Call | 60/72 | 20/24 | 24/24 | 16/24 | 16/24 | 3 | - |
| L1-MLP (finalist) | 56/72 | 19/24 | 24/24 | 13/24 | 12/24 | 4 | -5.6 [-15.3, +5.6]; 5 / 9; 0.42 |
| H-DiT (finalist) | 53/72 | 18/24 | 23/24 | 12/24 | 7/24 | 6 | -9.7 [-20.8, +1.4]; 5 / 12; 0.14 |
| O-DiT | 56/72 | 21/24 | 23/24 | 12/24 | 10/24 | 6 | -5.6 [-16.7, +5.6]; 5 / 9; 0.42 |
| O-MLP | 46/72 | 16/24 | 22/24 | 8/24 | 6/24 | 10 | -19.4 [-31.9, -6.9]; 3 / 17; 0.003 |

![Gate C](../../results/phase_5_8/figures/fig_gateC.png)

*Success per task on the 72 fresh confirmation trials (24 per task). The outcome (O) and per-tick (L1) models of each family were trained on
the same 17 020 candidates; the reference used all 90 206.*

Data-matched comparisons (same 72 trials, paired):

| Comparison | Success | Difference (pp, 95 % CI) | Discordant | p (sign test) |
|---|---|---|---|---|
| L1-MLP vs O-MLP | 56 vs 46 | +13.9 [+1.4, +26.4] | 16 / 6 | 0.053 |
| O-DiT vs O-MLP | 56 vs 46 | +13.9 [+2.8, +25.0] | 13 / 3 | 0.021 |
| L1-MLP vs O-DiT | 56 vs 56 | 0.0 [-11.1, +11.1] | 7 / 7 | 1.0 |
| H-DiT vs O-DiT | 53 vs 56 | -4.2 [-9.7, +1.4] | 1 / 4 | 0.38 |
| H-DiT vs L1-MLP | 53 vs 56 | -4.2 [-15.3, +6.9] | 6 / 9 | 0.61 |

The L1-MLP gain over O-MLP comes from repose (13 vs 8), reorientation (19 vs 16) and fewer losses (4 vs 10); it equals the DiT outcome model
trained on the same data. Planner latency on Gate C (one CPU thread, shared load): H-DiT 17.0 s, O-DiT 10.0 s, L1-MLP 0.65 s, O-MLP and the
reference 0.06 s per decision. The hybrid vetoed 7.4 % of candidates (pooled over smoke and confirmation calls).

Non-regression against the reference (EXECUTION_58: <= 3 trials below, losses + <= 1, no task down > 10 pp): L1-MLP fails narrowly (-4
trials; repose -12.5 pp; losses +1 passes). H-DiT fails (-7 trials; repose -16.7 pp; losses +3). O-DiT fails (-4 trials; repose -16.7 pp;
losses +3). No learned arm passes, so by the plan's rule outcome-model planning is frozen for Phase 6 (DECISION_58.md).

## 6b. Hypotheses: supported, inconclusive, falsified

| Hypothesis | Status |
|---|---|
| A per-tick world model improves closed-loop planning over an outcome model trained on the same data | inconclusive (beats O-MLP, p = 0.053; equals O-DiT) |
| Per-tick or hybrid planning keeps the Phase 5.7 reference level | falsified at this data scale (all fail non-regression) |
| An L1 contact-viability screen improves the outcome model it filters | not supported (H-DiT 53 vs O-DiT 56; smoke H-MLP = O-MLP) |
| DiT beats a matched-size MLP | supported for outcome models (p = 0.021 fresh; p = 0.039 held-out combination); not for the per-tick model |
| Geometry inputs improve transfer to a new tool–object combination | not supported (closed loop within noise; only MLP G2 passed the offline gate) |

Per EXECUTION_58 §5, the hierarchical, geometry-conditioned world-model claim would need the L1 + outcome interface to pass non-regression
and to improve a held-out contact-transition metric. It does neither: the hybrid fails non-regression, and L1's face-change detection
(AUROC 0.63-0.66) is below the outcome models' (0.84-0.85). The paper claim stays outcome-model planning with an L1 diagnostic.

## 7. Videos and figures

| File | Content |
|---|---|
| results/phase_5_8/videos/wm_per_tick.mp4 | per-tick L1 predictions vs the simulator on 9 held-out validation candidates (3 face changes, 3 refinements, 3 other motions; fixed sha256 order): recorded robot and tool in every panel, object from the simulator, L1-MLP (member mean) and L1-DiT (sample mean); per-tick rotation / COM error and predicted vs simulated tool-contact mode in the sidebar; 1.0x |
| results/phase_5_8/videos/cmp_{reorient,reposition,repose}.mp4 | same smoke roots under O, L1 and H (rows) with MLP and DiT (columns); first two thirds successes of H-DiT, then failures (curated) |
| results/phase_5_8/videos/overview_L1_MLP.mp4 | L1-MLP on the fresh confirmation trials, one column per task, 6 synchronized rounds; per task the failures (up to 2) come last (scripts/v58/ovw58.py rule; curated) |
| results/phase_5_8/videos/conf_repose.mp4 | fresh repose trials under the reference, O-MLP, L1-MLP and O-DiT (2 x 2), roots by the fixed rule with L1-MLP as ordering arm |
| results/phase_5_8/figures/*.png | figures above, fig_train.png (L1 training-loss terms) |

## 8. Failures and limitations

- L1 predicts face changes poorly from the deployable start state (recall 0.06 vs 0.18 from the teacher's first contact tick). The 40-tick
  rollout misses the contact-window entry: the planning-time TCP pose is up to 5.8 cm (p90) from where contact actually starts (I10). The
  closed-loop gain over O-MLP therefore does not come from better face-change prediction.
- The DiT per-tick model lost 8 of 36 smoke trials (vs 3 for L1-MLP); rollout samples at 2 DDIM steps are noisy.
- The hybrid gate rejects few candidates (6-15 %) and does not help the outcome model it filters (smoke: H-DiT 25 vs O-DiT 26, H-MLP 24
  vs O-MLP 24 of 36; fresh: H-DiT 53 vs O-DiT 56 of 72, losses 6 vs 6). Its vetoes are hard: a wrongly vetoed good candidate is lost to the
  planner, and the veto rate on truly lost candidates (7.4 %) is low.
- The reference's lead over every data-matched arm (60 vs at most 56 of 72) is confounded with data scale (90 206 vs 17 020 candidates);
  Phase 5.8 did not train O-DiT or L1 on all data.
- Geometry levels were tested with three training combinations and one held-out combination; the encoders have little geometric variety to
  learn from, so a null here does not rule out geometry conditioning with many more objects and tools.
- The cross-category non-regression clause (<= 5 pp below the cross-category reference) was not tested; Gate C ran the reference system only.
- All smoke-suite comparisons use 36 trials; intervals are wide (about +-15 pp).

## 9. Next steps (Phase 6)

See DECISION_58.md: (1) O-DiT vs the C_all recipe at equal (all) data with GPU inference, on new roots; (2) L1-MLP vs O-MLP vs O-DiT at
matched data on more seeds; (3) geometry conditioning only with many more objects and tools. The frozen factor definitions, checkpoints and
hashes are in results/phase_5_8/manifests/phase6_config.json. Roots 672-719 and 696-707 are now previously evaluated and must not be used
for Phase 6 selection.

## 10. Reproduction

Every step skips finished outputs (power-loss safe); commands in HANDOFF_58.md. Code: scripts/v58 (data58, geom58, l158 training / rollout,
trainb58 Gate B training, eval58 / gate58 offline evaluation, pred58 / predb58 planner adapters, runner58 / runner58s closed loop, smokeq58 /
gbclq58 / gbclqa58 / confq58 queues, conftab58 / gbtab58 / smokechk58 tables, fig58 figures, wmvid58 / vidcmp58 videos). Models:
results/phase_5_8/models; trial records: results/phase_5_8/eval/{smoke58,gbcl58,conf58}; tables: results/phase_5_8/analysis.
