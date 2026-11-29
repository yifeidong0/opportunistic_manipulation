# Phase 5.5b report: why learned-dynamics predictions stay wrong, and how to reduce the error

Updated: 2026-11-26 23:55 CET. Diagnostic extension of Phase 5.5 (plan: PLAN_55b.md; method: METHOD_55b.md; all tables: RESULTS_55b.md, generated from results/phase_5_5b/analysis). Nothing is committed (user rule).

Status: Complete (diagnosis, 11:29–14:45; training-data composition, 13:15–23:31). The error has two separate sources: support-face changes that the model cannot anticipate, and a train / planning input mismatch for small motions. Knowing the landing face is worth +11 Dev55 successes (privileged oracle). More face-change data improves face-change detection offline but not closed-loop success; at a fixed training size the face-change share has no effect, and adding all collected data keeps Dev55 level and raises placement success. All numbers are on development panels; nothing was evaluated on a sealed panel.

## 0. Answer in brief

**Question.** Since Phase 5.2, the learned outcome models that rank candidate primitives for model-predictive control (MPC) have kept large settled-end prediction errors, and no model change closed the gap to the simulator ranking the same candidates (Phase 5.5 test panel: B-final 77/144 vs the privileged T1 simulator teacher 124/144). Why, and what would reduce the error?

**Answer.** The error is not one quantity. It has two sources that earlier phases averaged into one number:

1. **Face changes (tip-overs) carry most of the error, and every model mispredicts them.** On 587 held-out face-change candidates, every learned model has a median settled rotation error of 78–89°, close to predicting no motion (91°). This is a classification failure, not a pose-regression failure. Given the true landing face, the planning-consistent face head's pose error is 17.5° median. The landing face is physically well determined: under ≤ 1 mm / 0.5° nudges the most frequent face occurs in 86 % of runs. It is also learnable once a face change is known to occur: gradient-boosted trees trained on face changes only pick the right face for 85 % of them, against 42 % for always picking the most frequent direction. What fails is predicting **whether** the block tips over at all. Face changes are 3.3 % of the training candidates (662 of 19 949). The models fit the training flips (99.8 % flip recall on training data) but rank held-out flips only moderately (AUROC 0.85–0.91). The median probability they give the true landing face is 0.002 (MLP) to 0.06 (trees). Among training flips, the nearest neighbour in input space lands on a different face in 67 % of cases.
2. **For small motions, the Phase 5.5 models are queried with inputs that differ from their training inputs.** The trainer builds inputs from the realized trajectory: the tool pose at contact, the feedback-adjusted commands, and a masked history. The MPC queries with the intended pre-contact pose, dry-run nominal commands and the decision history. On 4 000 matched candidates, giving B-combined the trainer's inputs instead of the planning inputs lowers its refinement error from 8.3° to 3.8°. Retraining on the planning-time inputs lowers held-out refinement error from 9.3° (B-combined) to 5.4°, and other-motion error from 11.6° to 8.1°.

**Not the cause.** Label, frame and decoding errors: every round trip is exact (0.00°). Model capacity: 1 and 10 decision groups are fitted to ≤ 0.07°. Chaotic physics for small motions: nudged replays of refinements spread by 0.3° median.

**Closed loop.** Fixing the input mismatch does not raise Dev55 success: 31/72 (face head) and 28/72 (plain head), against 34/72 for B-combined (n.s.). Giving the same model the simulated landing face of each candidate (privileged) raises success to 42/72 (+15.3 pp over the face head, p = 0.027) and cuts physical losses from 16 to 4. Adding the simulated loss flag adds one success (43/72). Repose is the exception: even with the oracle it stays at 5/24, because the remaining failures are placement after the face change.

**Training-data composition** (Section 5b; user request). We collected 8 696 new face changes from sampled table-edge, rail-edge and table–rail junction states, plus refinement data on all six faces (training pool 90 206 candidates, 10 671 face changes).
- At a fixed training size of 20 000, raising the face-change share from 0 to 50 % raises held-out face-change average precision from 0.07 to a plateau of 0.26–0.28 (reached at 10 %). Dev55 success stays at 23–31/72 with no trend, below the 37 299-candidate reference (36/72).
- Controls trace that deficit to the smaller training set, not to the source of the remaining data (25 % face changes with a planning-distribution remainder: 26/72) and not to batch sampling (36/72 with uniform batches).
- Training on all 90 206 candidates gives the best offline model (average precision 0.39 vs 0.28) but no Dev55 gain (37 vs 36/72; 11 vs 10 discordant). On the placement panel it reaches 21/48 against 7/48 (17 vs 3 discordant, p = 0.003); that panel's starts come from the same sampler as part of the new training data.

**How to reduce the error** (Section 6): treat face-change prediction as a rare-event detection problem with its own data and evaluation; train on planning-time inputs (already shown to reduce small-motion error); and make the planner robust to the remaining uncertainty rather than expecting an exact pose for tip-overs.

## 1. Question and approach

The learned model predicts, for each candidate primitive at a decision state, the block's settled centre of mass and rotation after execution, plus the probability of physical loss. The MPC ranks the candidates by the goal cost of these predictions. We followed the seven-step debugging plan given by the user (PLAN_55b.md):

1. Audit labels and frames.
2. Test physical predictability by re-executing recorded candidates.
3. Evaluate with an oracle mode, offline and in closed loop.
4. Progressive overfit.
5. Observability (similar inputs with different outcomes).
6. Separate the outcome classification from the regression.
7. Measure distribution shift.

Every comparison uses the same candidates for every model. Held-out data are the Dev55 and ValPred55 decision groups (1 205 groups, 13 684 candidates), which no model was trained on.

## 2. What was ruled out

- **Labels, frames, decoding (H1).** The recorded settled end and the branch episode's settled end agree exactly. The training target, encoded and decoded back, is exact (0.00° maximum over 4 000 candidates).
- **Capacity / optimisation (H5).** With planning-time inputs, the model fits 1 and 10 decision groups to ≤ 0.07° on every outcome type. At 100 groups, refinements and other motions are fitted to 1.8–2.3°. Face changes reach a median of 1.3° but a p90 of 61°: even in training data some flips are not fitted until many more examples exist.
- **Physical chaos for ordinary motions (H2).** Nudged replays (≤ 1 mm, ≤ 0.5° yaw) of recorded refinements spread by 0.3° median, and of other motions by 0.8°. Only 2 % and 10 % of these candidates ever change face under nudges.

## 3. Cause 1 — training inputs differ from planning inputs

The Phase 5.4 / 5.5 data builder (fixed41 via build54) takes each training example from the executed trajectory. Its inputs are the realized tool pose at contact, the 40 realized feedback-adjusted commands, and a history masked at the decision tick. At planning time none of these exist, so the MPC substitutes the intended pre-contact pose, the dry-run nominal commands, and the real decision history.

On 4 000 matched candidates, swapping one input block at a time shows that each block contributes:

| B-combined inputs | Refinement error (median) |
|---|---|
| Planning inputs (as used by the MPC) | 8.3° |
| History masked, as in training | 6.4° |
| Realized state, actions and masked history | 4.6° |
| The trainer's own tokens | 3.8° |

Full54 (Phase 5.4) is insensitive to the swap (7.3–7.4°), so the mismatch is specific to the Phase 5.5 B-models.

The fix is to train on recorded decision groups, using the inputs the MPC builds at decision time ("planning-consistent" models; METHOD_55b.md). On the held-out set this lowers refinement error from 9.3° (B-combined) to 5.4° median (p90 from 26.9° to 15.5°) and other-motion error from 11.6° to 8.1°. Ranking quality is unchanged: same-root top-1 recall is 56–58 % against 57 % for B-combined.

## 4. Cause 2 — the model cannot tell whether the block tips over

The face-change error decomposes into three steps:

- **Will the support face change?** This step fails. Held-out AUROC is 0.85 (MLP face head) and 0.89–0.91 (gradient-boosted trees), at a 4.4 % base rate. The median probability assigned to the true landing face is 0.002 (MLP) and 0.01–0.06 (trees). The MLP's flip precision and recall at the decision threshold are 37 % / 38 %. Prior correction (rescaling face-change probabilities from the 25 % training-batch rate to the true 3.3 % rate) improves mid-range calibration but lowers argmax accuracy from 29 % to 12 % at unchanged AUROC.
- **Onto which face?** This step is largely learnable. Trees trained on face changes only predict the landing face correctly for 85 % of held-out face changes, against 42 % for the most frequent direction. Encoding the landing face relative to the push direction instead of in the block frame does not help (75 %).
- **With what pose?** Given the true landing face, the face head's rotation error is 17.5° median (p90 46.5°), and its centre-of-mass error is 6.0 cm median.

**Physical predictability bounds the first two steps but is not the bottleneck.** Forty recorded face changes were each re-executed 17 times. The most frequent landing face occurred in 86 % of the runs on average, and the face-change / no-change outcome in 88 %. The learned models reach 15–29 %. Edge flips (eflip5) are the least predictable family (ceiling 75 %) and table pivots reach 89 %.

There is real sensitivity. Some nudge changes the face for 52 % of these candidates. Even the exact replay with the stored 5-decimal parameters lands on the recorded face in only 75 % of cases, against 100 % for refinements. Part of the face-change label noise is therefore irreducible at the resolution at which states and parameters are recorded.

**Why the face-change step fails: too few, inconsistent examples in a large input space.** With 662 training flips, the models memorise them (99.8 % training flip recall) but do not generalise. The nearest training neighbour of a training flip, in normalised input space, lands on a different face in 67 % of cases. Held-out non-flip error also rises with the distance to the training data, from 5.1° in the nearest quartile to 10.6° in the farthest (H7). The data-scaling test (Section 5) measures whether more face-change data change this.

## 5. Closed-loop consequences

Dev55 (72 trials: 24 roots × 3 tasks, the same goals, full candidate pool and 24-decision protocol):

| Arm | Successes | Physical losses |
|---|---|---|
| B-combined | 34/72 | 10 |
| B-final | 37/72 | 11 |
| Full54 | 23/72 | 8 |
| Planning-consistent face head | 31/72 | 16 |
| Planning-consistent plain head | 28/72 | 15 |
| Planning-consistent face head, prior-corrected | 29/72 | 14 |

No paired difference against B-combined is significant (sign-test p ≥ 0.31). Better small-motion prediction therefore does not by itself raise task success.

**Oracle mode (privileged diagnostic).** Each candidate is also simulated, and the simulator supplies only its outcome mode: the landing face and the loss flag. The pose within that face, and therefore the cost the MPC ranks, still come from the planning-consistent face head. Everything else is unchanged (same model, pool, cost and protocol).

| Task | Face head | Oracle mode |
|---|---|---|
| Reorientation | 13/24 | 16/24 |
| Reposition | 16/24 | 22/24 |
| Repose | 2/24 | 5/24 |
| **Total** | **31/72** | **43/72** |
| Physical losses | 16 | 3 |

Paired on the same 72 trials, oracle mode beats the face head by +16.7 pp (17 vs 5 discordant, sign-test p = 0.017, 95 % root bootstrap [+5.6, +29.2]) and B-combined by +12.5 pp (17 vs 8, p = 0.11).

Offline, on the 1 205 held-out groups, the true landing face halves the mean ranking regret of the same model (16.0 → 7.5 cost units) and raises same-root top-1 recall from 56 % to 61 %. The true loss flag adds little offline (7.1, 62 %).

**The landing face alone carries the gain.** A second privileged arm gives the learned model only the simulated landing face and keeps its own p(loss). It reaches 42/72 with 4 physical losses: +15.3 pp over the face head (16 vs 5 discordant, p = 0.027, [+2.8, +27.8]). Adding the loss flag changes almost nothing (oracle mode vs oracle face: 43 vs 42, 7 vs 6 discordant, p = 1.0). Most of the face head's physical losses (16) therefore come from mispredicted face changes rather than from the loss head.

Correct landing-face prediction alone is therefore worth about eleven successes on Dev55. That is most of the distance from the learned arms (31–37/72) towards the simulator teacher, whose Dev55 run is partial: 34/42 trials, 16/24 on repose.

**Repose is the exception.** With the oracle mode, repose rises only to 5/24, against 16/24 for the T1 teacher. All 18 non-lost repose failures end on the goal face, but a median 18.6 cm from the goal position after the 24-decision limit (rotation 10.1°). The remaining repose gap is placement after the face change, which the outcome-mode oracle does not touch.

The T1 teacher also differs from every learned arm (Phase 5.5 and 5.5b) in its candidate pool: it uses multi-scale refinement candidates (`--refine-multi`) and a tolerance-aware selection cost on simulated outcomes. The repose-only pool check separates the pool from prediction for this gap:

| Arm | Repose success, with refinement candidates | Repose success, without |
|---|---|---|
| Face head | 5/24 | 2/24 (3 vs 0 discordant) |
| Oracle mode | 4/24 | 5/24 (2 vs 3 discordant) |

With the landing face known and the finer candidates available, non-lost failures still end a median 15.4 cm from the goal, against 7.0 cm for the teacher's failures. The remaining repose gap therefore lies in the learned prediction of the pose and translation after a face change, or in the selection cost (the teacher uses a tolerance-aware hinge cost on simulated outcomes), not in the candidate pool.

## 5b. Training-data composition (part 2)

**Conclusion.** At a fixed training size, the share of face-change samples does not change closed-loop success. What matters is the amount of training data from the states the planner visits. Adding the new face-change and refinement data on top of all existing data keeps Dev55 success level and raises success on same-face placement goals. Plan and hypotheses: PLAN_55b_DATA.md (written 13:52, amendments 15:57 and 23:00, each before the corresponding results); all tables: RESULTS_55b.md Sections 9–11.

### Data

The user asked for more face-change samples from three extrinsic-dexterity situations (table edge, rail edge, table–rail junction), more refinement data on all faces, and a two-dimensional ablation of their shares at a training size of the current order (about 20 000 candidates).

- **Start states.** A sampler (scripts/v55b/mkstarts55b.py) places the block at the table edge (footprint 2.5 cm beyond to 2 cm inside), resting on the rail edge, flat against the rail side, or anywhere on any of its six faces (refinement). Every start is settled and validated before use.
- **Recording.** The privileged simulator teacher records every simulated candidate of each decision group. Edge states use a flip-seeking candidate pool (edge flips, table pivots, fixture pivots), refinement states a refinement pool (multi-scale slides, yaw arcs, pokes). With the ordinary pool only 3–8 % of edge-state candidates changed face.
- **Training pool** (scene ids 1000–1999, the Phase 5.5 training range): 90 206 candidates, of which 10 671 face changes, 25 105 refinements and 54 430 other outcomes.

| Source | Candidates | Face changes |
|---|---|---|
| Phase 5.5 training groups | 19 949 | 662 |
| Teacher, face-change goals (T1flip) | 17 350 | 1 006 |
| New edge-state starts | 46 957 | 8 696 |
| New refinement-state starts | 5 950 | 307 |

- **Held-out sets**, never trained on: the natural Dev55 / ValPred55 groups (13 684 candidates, 4.4 % face changes), held-out edge-state groups (1 477, 15 % face changes) and refinement-state groups (515). Collection was interrupted by two power losses (14:56, ~17:08); the integrity checks and the deadline changes are in DECISIONS E18–E22.

### Face-change share at a fixed training size (N = 20 000)

Five cells, each with the same face head (planning-consistent inputs, ensemble of 3, 6 000 steps, uniform sampling, one seed), differing only in the share of face changes; the rest is drawn uniformly from all non-face candidates.

| Face-change share | 0 % | 3 % | 10 % | 25 % | 50 % |
|---|---|---|---|---|---|
| Face-change average precision, natural set | 0.07 | 0.20 | 0.26 | 0.28 | 0.27 |
| Face-change average precision, edge-state set | 0.18 | 0.29 | 0.33 | 0.36 | 0.32 |
| Refinement / other error, median | 5.2° / 7.8° | 5.5° / 7.9° | 5.5° / 8.0° | 5.8° / 8.4° | 6.4° / 9.0° |
| Dev55 success (72) | 23 | 27 | 25 | 24 | 31 |
| Placement panel success (48) | 13 | 7 | 12 | 13 | 14 |

Face-change detection rises up to a share of about 10 % and then levels off. The error on motions that keep the face grows slowly; at 50 % it exceeds the plan's 1° tolerance. Closed-loop success shows no trend with the share (50 % vs 0 %: 15 vs 7 discordant trials, p = 0.13) and every cell is below the reference face head trained on 37 299 planning-distribution candidates with 25 % face-change batches (PC_face_flip, 36/72). Hypothesis D1 (a higher share helps, without hurting other outcomes) is therefore not supported in closed loop.

The N = 10 000 grid over face-change share × refinement share gives the same picture offline. Average precision rises with the face-change share, refinement error falls with the refinement share (median 7.3–8.1° at 10 %, 5.5–7.0° at 50 %), and a cell with no "other" data cannot predict other motions (21.9° median at 50 % face changes + 50 % refinement). The cell chosen by the pre-registered rule (25 % face changes, 30 % refinement) reached 28/72 on Dev55 and 14/48 on the placement panel.

### What explains the deficit: four controls

The sweep cells differ from the reference in four ways at once: training size (20 000 vs 37 299), the origin of the non-face remainder (half of each cell came from edge-state starts), batch sampling (uniform vs 25 % face changes) and the face share. Four controls, pre-registered at 23:00 (DECISIONS E23), separate these. Reading rule: a difference counts only if it exceeds the retrain difference of the reference recipe (2 trials on Dev55, 2 on the panel) and has sign-test p < 0.05.

| Model (one seed each) | Training data | Dev55 (72) | Panel (48) | Face-change AP | Top-1 recall |
|---|---|---|---|---|---|
| PC_face_flip (reference) | planning distribution, 37 299; 25 % face batches | 36 | 7 | 0.28 | – |
| C_plan_s1: same recipe, seed 1 | same | 34 | 9 | 0.28 | 0.61 |
| C_plan_u: uniform batches | same | 36 | 11 | 0.30 | 0.62 |
| S20p_f25: 25 % face changes + planning remainder | 20 000 | 26 | 6 | 0.27 | 0.58 |
| S20_f25: sweep cell | 20 000 | 24 | 13 | 0.28 | 0.56 |
| C_all: all collected data | 90 206; 25 % face batches | **37** | **21** | **0.39** | 0.61 |

- **Size, not source or sampling.** Replacing the edge-state remainder with planning-distribution data does not recover the deficit (S20p_f25 26 vs S20_f25 24; 17 vs 15 discordant). Uniform batches match the oversampled reference (36 vs 36). Both 20 000-candidate cells stay 8–12 successes below the 37 299-candidate models. This experiment does not separate total size from the amount of planning-distribution data, because the two move together.
- **Adding all data.** C_all is the best model offline: face-change average precision 0.39 vs 0.28, refinement error 4.6°, same-root top-1 recall 0.61. On Dev55 it is level with the reference (37 vs 36; 11 vs 10 discordant, p = 1.0) and with the seed-1 retrain (37 vs 34; 12 vs 9, p = 0.66). On the placement panel it reaches 21/48 against 7/48 (17 vs 3 discordant, p = 0.003) and 9/48 for the retrain, which passes the reading rule; it is level with B-combined (21 vs 17; 13 vs 9, p = 0.52).
- **Caveat on the panel gain.** The placement panel's starts are drawn by the same refinement-state sampler as 5 950 of C_all's training candidates (different scene ids), so for that data source the panel is in-distribution. The gain shows that refinement data on all faces help same-face placement from such states. It does not show a general improvement.
- **Offline metrics and closed loop.** Across the ten closed-loop models of part 2, Dev55 success follows offline ranking quality more than face-change detection alone. Spearman correlations: mean same-root regret −0.68 (p = 0.03), face-change average precision 0.68 (p = 0.03), top-1 recall 0.58 (p = 0.08). Both mostly separate the large-data models (regret about 13, 34–37 successes) from the 20 000- and 10 000-candidate ones (regret 15–17.5, 23–31 successes).
- **Remaining room.** With the simulated landing face, the same kind of model reached 42/72 (Section 5). C_all's 37/72 is not distinguishable from that (9 vs 14 discordant, p = 0.40), but its own landing-face prediction is still far from the oracle: right for 30 % of held-out face changes, median rotation error on face changes 89°.

Hypotheses of PLAN_55b_DATA:
- **D1** (face-change share): not supported. Detection improves up to about 10 %, closed loop does not.
- **D2** (refinement data): supported offline in the grid. In closed loop only in combination (C_all on the placement panel); not isolated.
- **D3** (interior optimum): partly. "Other" data are needed (a cell without them fails on other motions), but no interior share improved closed-loop success.

## 6. How to reduce the error: recommendations

Ranked by measured expected value. "Measured" marks evidence from this phase; "proposed" marks untested steps.

1. **Make face-change prediction its own target and gate (measured).** In closed loop, the simulated landing face alone raises Dev55 success from 31/72 to 42/72 (+15.3 pp, p = 0.027), cuts physical losses from 16 to 4, and halves the offline ranking regret. No other single change measured since Phase 5.2 has come close.
   - Evaluate face-change detection with average precision and recall at the operating point, not with mean rotation error.
   - Gate MPC work on it, as in the user's rule.
2. **More face-change samples alone are not enough (measured in part 2).**
   - The landing face is nearly determined physically (86 % ceiling), and it is learnable once a change is known to occur (85 %). The model fails on whether a change happens.
   - Six times more distinct face changes (1 668 → 10 671, from edge states) raise held-out average precision from 0.28 to 0.39. The model still puts the right landing face first for only 30 % of held-out face changes, and Dev55 success does not change (37 vs 36/72).
   - Raising the share at a fixed size trades away planning-distribution data and lowers closed-loop success (Section 5b).
   - Next steps on this lever: soft labels (item 3), physically designed tipping features (contact point relative to the support edge, moment arm, push direction relative to the tipping axis) and a dedicated face-change classifier evaluated by the closed-loop gain it recovers towards the oracle (42/72).
3. **Train on all collected data, and never trade planning-distribution data for targeted data (measured in part 2).** The all-data model is the best offline, level on Dev55 and better on same-face placement (21 vs 7/48). At a fixed training size, closed-loop success follows the amount of data from the states the planner visits. Targeted data should be added, not substituted.
4. **Use soft labels for sensitive face changes (proposed).**
   - Evidence: 52 % of recorded face changes change face under ≤ 1 mm nudges, and the exact replay of a recorded face change reproduces its face in only 75 % of cases. A single simulated label is therefore a noisy sample of a distribution.
   - Proposal: label each training face change with the landing-face distribution of a few nudged re-simulations (17 runs cost about 30 s per candidate), and train P(face) against it. This addresses the irreducible part and gives the MPC calibrated probabilities.
5. **Train on planning-time inputs (measured; adopt by default).** This lowers held-out small-motion error by about 40 % (refinement 9.3° → 5.4°) at no cost. It did not change closed-loop success on its own, because face changes dominate the failures.
6. **Repose placement after the face change (measured diagnosis; partly addressed in part 2).**
   - With the oracle landing face and multi-scale refinement candidates, repose stays at 4–5/24, against 16/24 for the teacher; failures end about 15–19 cm from the goal.
   - The remaining candidates are the learned translation after face changes (6.0 cm median centre-of-mass error given the true face) and the selection cost (the teacher uses a tolerance-aware hinge cost).
   - Refinement data on all faces raised same-face placement from refinement-sampler starts (21 vs 7/48 with all data), but Dev55 repose stays at 3–5/24 for every learned model. A matched test of the hinge cost for the learned arm is proposed.
7. **Planner robustness to residual face-change uncertainty (proposed).** Edge flips have a 75 % physical ceiling. The MPC should prefer candidates whose landing-face distribution is concentrated, rather than trusting a point prediction.

## 7. Gate status

The user's gate is median < 15° and p90 < 25° settled rotation error. MPC work should resume only after flip recall, the conditional pose error and the refinement error pass. Held-out natural set, planning-consistent face head (part 1) and the all-data model (part 2):

| Quantity | Face head (part 1) | All data, C_all (part 2) | Gate |
|---|---|---|---|
| Refinement rotation error | 5.4° median / 15.5° p90 | 4.6° / 13.2° | passes |
| Other-motion rotation error | 8.1° / 31.8° | 7.5° / 27.9° | median passes, p90 fails |
| Face-change rotation error (own landing face) | 89.4° / 102.9° | 89.0° / 102.7° | fails |
| Face-change pose error given the true landing face (conditional) | 17.5° / 46.5° | not measured | fails |
| Flip recall (precision) | 38 % (37 %) | 35 % (49 %) | fails (no numeric bar declared; far from usable) |

By the user's rule, MPC work should not resume on these models.

## 8. Limitations

- **Development data only.** All closed-loop numbers are on Dev55, a development panel on which B-combined and B-final were selected in Phase 5.5, so they are not untouched baselines. No sealed-panel evaluation was run in 5.5b.
- **Nudge scale.** The physical ceiling is defined relative to ≤ 1 mm / 0.5° nudges. Simulation is deterministic, so a different state resolution gives a different ceiling. The 40 face-change candidates come from T1-recovery training roots.
- **Classifier test.** The tree classifiers use the same flattened planning inputs as the MLP. A physically designed feature set (contact point relative to the support edge, moment arm, push direction relative to the tipping axis) was not tested.
- **Untested combination.** The planning-consistent models change only the training inputs; they were not combined with B-combined's ranking loss.
- **One seed.** Each trained model has one seed (ensemble of 3 members). The only retrain (PC_face_flip recipe, seed 1) moved Dev55 by 2 and the panel by 2 trials; seed variance of the other models is not measured.
- **Data composition.** The new face changes come mostly from edge-state starts with flip-seeking candidate pools, which the planner rarely visits, and the placement panel shares its start sampler with the refinement training data. The size effect is not separated from the amount of planning-distribution data. The two collection interruptions changed only the timing, not the data definitions (DECISIONS E18–E22).

## 9. Reproduction

See HANDOFF_55b.md for every command; analysis outputs are in results/phase_5_5b/analysis and models in results/phase_5_5b/models. Part 2: data collection scripts/v55b/genteach55b.sh (starts mkstarts55b.py), pooled cache and sweep / grid cells scripts/v55b/grid55b.py, controls scripts/v55b/ctl55b.py, pipelines sweep55b.sh → sweepcl55b.sh → ctlq55b.sh, tables sweeptab55b.py (analysis/sweep20k.md) and ctltab55b.py (analysis/ctl55b.md), grid choice pickgrid55b.py (analysis/grid_pick.json). Closed-loop trials: results/phase_5_5/eval/dev55/<task>/<tag> (tags S20_f00 … S20_f50, C_all, C_plan_s1, C_plan_u, S20p_f25, G10_f25_g30) and results/phase_5_5b/eval/panel/repose/PL_<tag>. Code state: commit 4e6b0a41 plus uncommitted Phase 5.5 / 5.5b scripts (user rule: nothing is committed).
