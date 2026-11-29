# Phase 3.12 results — one interaction DiT as world model and planner (updated in place)

Updated: 2026-11-23 21:22 CET. **Status: CLOSED — diagnosis complete.** Gate A passed; Gate B NOT MET (ensemble beats the DiT on every held-out slice and in same-start ranking); Gate C NOT VIABLE (DiT-MPC 63 / 104 = 60.6 % vs Anchor-MPC 70 / 104 = 67.3 % on the 120-scene quarter; paired 60 vs 67 of 101, p = 0.12). Gate D, the DiT-Plan quarter and the ablation chain were dropped (user, 18:36). Page: https://claude.ai/artifact/7Ywf2tripjtJXN8SwFFiEm (private, version 1). Chinese report: REPORT_312.md.

## 0. Decisions taken at the start (the plan leaves them open; recorded before any result)
1. **Baseline of record.** `anchor311` exactly as registered in Phase 3.11 (CONTROLLERS_311.json; L1 = results/phase_3_8/models/l1_38b, L2 = l2_38b_all_s0, route step on). Its FINAL311 records (results/phase_3_11/eval/final/anchor311, 480 scenes, seed 0) are reused as the Anchor-MPC arm; no rerun (same frozen evaluator, same scenes, same seed). A 6-scene prefix reproduction is run first to confirm determinism of the port.
2. **Where the DiT replaces L1.** DiT-MPC replaces the tick model of the LOCAL planner (MPC36 `rollout_core`, every decision, H = 40 ticks, K ≤ 24 candidates). The route step (L2 shortlist + tick-level closed-loop imagination with `step_members`) needs a tick-stepping model and keeps the anchor's L1 + L2 unchanged. So the DiT-MPC contrast isolates the local predictor; the route level is common to both arms.
3. **Chunk definition.** One training chunk = one executed primitive from the first post-navigation tick t0 (phase ACQ start; the robot is at its pre-contact pose, which is exactly the state the local planner imagines from: it teleports the TCP to the candidate's pre-contact pose and rolls the core actions) to the episode end (released and settled, or the recorded endpoint). Eight future anchors at t0 + ceil(k·H_c/8), k = 1..8, with the horizon H_c as conditioning: H_c = the recorded core length (60 % of samples) or a random horizon in [8, min(1.5·core + 8, 200)] (40 %), truncating the record or extending it by holding the last state with zero actions. At inference H_c = 40 (the local planner's horizon). 30 % of chunks start inside the contact phase (random t0 ≥ ACQ start) so that mid-contact replanning states are covered.
4. **Tokens (typed continuous vectors, all in the Phase 2.8 interaction frame F of the start state: origin = object COM, z up, x toward the nearest tool point).** context (59 scalars of the frozen L1 feature builder, `local` variant, + table-edge presence/distance/direction + H_c), 5 pooled geometry tokens (object / tool / 16 nearest tool-object pairs / 12 support points / 8 fixture pairs, each through a PointEnc of the frozen L1 architecture with its own weights) + the 16 pair points as individual relation tokens, 4 history tokens (object pose/twist and the 3 × 17 contact tokens at t0 − 2, −4, −6, −8 ticks; absent flag when unavailable), 8 action tokens (nominal TCP pose at each anchor from kinematic integration of the tick actions, mean action of the interval, jaw, anchor time), 8 future tokens (object displacement, rotation increment as 6-D, twist, measured TCP pose, 3 × 17 contact tokens, support direction, ended / lost flags, time), 1 goal token (object pose + which of position / orientation is specified; absent under the future mask), 2 configuration tokens (grasp T_GT; fixture box). Geometry enters only through the frozen feature builder (object / tool point tables indexed by asset, no identity embedding).
5. **Model.** DiT: hidden 256, 8 blocks, 4 heads, adaLN-Zero on the diffusion step, type / time / mask embeddings; ε-prediction, cosine ᾱ, T = 100, DDIM sampling (10 steps at inference). Masks: future 65 % / action-and-future 25 % / configuration 10 % (in the configuration mask the tool-, pair- and fixture-dependent geometry tokens and scalars are dropped so that the grasp / fixture cannot leak through geometry). EMA 0.999, AdamW 3e-4 cosine, batch 256, mixed precision, checkpoints every 1,000 steps with optimizer and RNG state.
6. **Data.** Phase 3.8 pool (10 collectors, 7.18 M ticks) + Phase 3.11 play seed 0 (U / P / G1 / G2, 1.30 M ticks). Held-out = root lineages: Phase 3.8 sha256(ctx|scene:root) % 5 == 0 plus the 4 Phase 3.7 held-out contexts (the seg38 rule); Phase 3.11 the seg311 rule (val roots and ctx_holdout contexts, which are the lineages of the Phase 3.11 offline gate). The historical ensemble l1_38b saw only roots F + Fd (2.66 M ticks) and no 3.11 play: a data disadvantage noted in every comparison; `l1_38b_all` (whole 3.8 pool) and a deterministic Transformer on identical chunks are the matched-data controls.
7. **DiT-MPC scoring.** The frozen MPC36 cost is kept unchanged (CVaR over the worst 40 % of "members" of the stage cost + 0.15 · spread + edge risk); the members are N = 8 DiT futures per candidate instead of 5 ensemble members, interpolated from the 8 anchors to the 40 ticks the cost reads. No new cost term in the primary arm (the plan's P(desired support change) bonus is a named diagnostic, off by default).
8. **DiT-Plan.** Same checkpoint, action-and-future mask conditioned on the goal; N = 24 action–future samples; each decoded action = 8 nominal TCP waypoints executed through the anchor's waypoint machinery (navigation legs to the first pose, then the poses) with the frozen workspace / fixture-sweep / IK filters; scored by the frozen stage cost on its own paired future (plus edge risk); bounded prefix (2 ticks, as MPC36) then replan; route step off.
9. **Sequencing (decided 16:30, before any gate result).** Gate C (120 scenes, both primary arms) is launched as soon as the primary checkpoint is final, in parallel with Gate B / Gate A on the CPU, instead of after a Gate B promotion decision: the closed-loop question is the purpose of the phase, Phase 3.11b showed offline accuracy and closed-loop success decouple, and the smoke panel costs ≈ 3 h of a 20-core machine. Gate B still decides Gate D (the 480-scene panel) together with the Gate C viability rule, and every smoke record is kept whatever Gate B says. The ablation training chain is paused during Gate C (memory and GPU heat) and resumed afterwards.
10. **Gate C panel.** A hash-selected quarter of FINAL311: 120 scenes, stratified over stratum (ID / unseen instance / unseen category) × task family × fixture presence, seed 0 (QUARTER312_ids.txt, fixed before any Phase 3.12 model exists).
11. **Scope narrowed to a diagnosis (user, 18:36, after the training curve and before any gate result).** The primary DiT's validation plateaued from ≈ 10k of 40k steps (§2.1), so the phase is reduced to the two measurements that settle the question: (a) Gate B — DiT vs the historical ensemble on identical held-out chunks (prediction error, support-change coverage, same-start ranking), and (b) the DiT-MPC 120-scene smoke — whether a different predictor changes closed-loop outcomes and, where it fails, whether the failure sits in proposal, ranking, contact execution or rollout latency. Dropped: Gate D (480 scenes), the DiT-Plan quarter evaluation (its 40 jobs are kept in jobs/q312_eval_ditplan_deferred.txt; the single plumbing scene stays as a feasibility note), and the five ablation trainings (deterministic Transformer, future-mask-only, no-history, 30 % / 10 % data). The DiT is treated as a diagnostic baseline, not a final model.

## 1. Method as implemented (code: src/opportunistic_play/phase312/{chunks312,dit312,ditwm312}.py, scripts/v312/)
**Data and chunks (chunks312.Data312).** All play roots are loaded into memory once (8.36 M ticks: Phase 3.8 pool A–Fd 7.07 M + Phase 3.11 play
seed 0 U/P/G1/G2 1.30 M; 1,068 contexts; 193,252 episodes with a record and a non-navigation phase; 1,701 navigation-only and 76 too-short
episodes dropped). One chunk per episode: context tick td (decision state) and core start t0 (first ACQ tick); 8 anchors at t0 + ceil(k·Hc/8).
Training sampler: episodes drawn with class floors (support change ≥ 12 %, no contact ≥ 6 %, handoff ≥ 5 %, lost ≥ 4 %, otherwise natural
shares), 30 % mid-contact starts (t0 random inside the contact phase, td = t0), horizons Hc = natural record end (50 %), 40 ticks = the
planner's horizon (20 %), random in [8, 1.5·core + 8] (30 %), history dropped for 30 % of chunks.
Split (lineage-disjoint): train 143,520 episodes (6.18 M ticks; 129,603 from 3.8, 13,917 from 3.11; 20,426 support changes; 68 objects, 43 tools;
25,652 same-start sibling groups of ≥ 3 branches), val 37,304, ctx_holdout 12,428 (4 Phase 3.7 contexts + 3.11 contexts with sha256(ctx) % 8 == 0).
**Tokens** as registered in §0.4 (47 tokens; widths ctx 64, relation 24, history 68, approach 9, action 17, future 81, goal 12, grasp 9, fixture 9;
point sets object 96×8, tool shape 64×8 (TCP frame), tool 64×8 (frame F), 16 pairs × 24, 12 support × 7, 8 fixture × 10). Rotations as 6-D.
**Model (dit312.DiT312).** 8 blocks, width 256, 4 heads, adaLN-Zero on the sinusoidal step embedding; per-type linear encoders, per-set
PointEnc (2 layers, max + mean pool) + projection; type, slot and flag (known / noised / absent) embeddings; zero-initialised output heads
(approach, action, future, grasp, fixture). 10.05 M parameters (printed by the evaluator). Cosine ᾱ with T = 100; ε-prediction MSE on noised
tokens (object displacement / rotation anchors weighted ×2); DDIM 10 steps at inference, x0 clamped to ±6.
**Training (train312.py).** AdamW 3e-4 (warm-up 1,000, cosine to 5 %), weight decay 0.01, batch 256, bf16 autocast, grad-clip 1.0, EMA 0.999,
40,000 steps (≈ 10 steps/s on the RTX 3080 laptop GPU ≈ 70 min per model), checkpoint every 1,000 steps with optimizer and RNG state (resumable).
Mask shares per step 65 / 25 / 10 %. Ablations with the identical recipe: deterministic Transformer (`--det`: unknown tokens read zeros, heads
regress the clean values), future-mask-only (`--masks 1,0,0`), no history (`--nohist`), 30 % and 10 % of the episodes (`--frac`, nested sha256 rule).
**DiT-MPC (ditwm312.DiTWM).** Implements the L1 interface of the local planner: `rollout_core(st, core[K,40,7], tp0, tR0)` builds K chunks
(object as measured, TCP at the candidate's pre-contact pose, history from a per-tick hook on the environment's `measure`, horizon 40), samples
8 futures (future mask), decodes the anchors (COM, rotation, TCP) and interpolates them to the 40 ticks (linear position, geodesic rotation);
returns the per-sample tracks as `cube_R_members` / `cube_p_members`, the chordal mean, the spread as `disagreement`, robot-contact probability
and force proxy from the predicted contact tokens. The frozen MPC36 cost, filters, executor, intent logic and the anchor's route step are unchanged.
**DiT-Plan (ditwm312.DiTPlan).** MPC36 subclass whose proposal step is: 24 samples of the action-and-future mask conditioned on the goal token
(desired COM xy and / or rotation in frame F, flags), decoded to a pre-contact pose + 8 TCP waypoints with per-leg speed caps from the anchor
spacing, table-clearance projection, workspace check, the frozen navigation legs, screening (`_finish`), fixture sweep and IK walk; survivors are
scored by the frozen cost on 8 DiT futures (future mask) and executed as ordinary MPC36 intents (2-tick prefix, replanning). Route step off.
**Evaluation (eval312.py).** The frozen Phase 3.11 evaluator (eval311g = eval311 + fix311) with the Phase 3.12 arms merged from
CONTROLLERS_312.json; records under results/phase_3_12/eval/<panel>/<arm>/ carry the DiT checkpoint path, sample / step counts and the
per-record rollout latency. Anchor-MPC = the FINAL311 anchor311 records (reproduced bit-exactly on a 6-scene prefix, RUN_LOG 13:30).

## 2. Results

### 2.1 Primary DiT training (dit_s0) — final
Run: `g312_chain` → `scripts/v312/train312.py --out results/phase_3_12/models/dit_s0 --steps 40000` (opman_gpu, RTX 3080 Laptop, bf16 autocast), started 13:26, OOM-killed at step 5,400 (14:27), resumed from the step-5,000 checkpoint at 14:46, finished 17:52 (3.2 h wall, 10.05 M parameters, GPU thermally throttled to ≈ 3 steps/s from 15:00). Outputs: `dit.pt` (net + EMA), `ckpt.pt`, `metrics.json`, `coverage.json`, `train_state.json`.

Training loss (ε-prediction MSE, running mean of 50 batches) at 40k: future mask 0.042, action mask 0.21, config mask 0.17; all three still decreasing slowly (figure: `results/phase_3_12/analysis/train_curve_dit_s0.png`).

Final validation (EMA weights, 1,024 held-out-lineage chunks, seed 2, future mask, DDIM 10 steps, 4 samples, error at the last anchor vs the recorded future; "no motion" = predicting the decision-tick pose):

| chunks | n | rotation, sample mean | rotation, median | rotation, closest of 4 | no-motion rotation | COM, sample mean | no-motion COM | sample spread |
|---|---|---|---|---|---|---|---|---|
| all | 1,024 | 23.9° | 13.9° | 15.4° | 28.5° | 3.0 cm | 5.9 cm | 15.1° |
| support change | 129 | 58.3° | 56.0° | 44.7° | 77.1° | 5.2 cm | 9.3 cm | 25.2° |
| no support change | 895 | 19.0° | 12.1° | 11.2° | 21.5° | 2.7 cm | 5.4 cm | 13.6° |

Reading (not a gate): the sample mean beats no-motion on every slice, by a wide margin on position and on support-change rotation, by a small margin on no-support-change rotation; the 512-chunk validation series (every 2k steps, seed 1) is flat from ≈ 10k steps on except support-change rotation (−2° over the last 20k). The closest-of-4 numbers show the samples spread across outcomes rather than collapsing to the mean. Whether this is better than the historical five-member ensemble on the same chunks (with its ranking metrics) is Gate B (§2.2, pending).

### 2.2 Gate B (offline, vs the historical ensemble) — FINAL 20:37: NOT MET
Held-out set (`scripts/v312/gateB312.py`, seed 0): 5,473 chunks never used in training by lineage — 2,835 from the Phase 3.8 archive's held-out lineages (ho38; 824 with a support change) and 2,638 from Phase 3.11 play (ho311; 963 with a support change) — random held-out episodes, support-change episodes, and all members of 150 same-start sibling groups per source (for ranking). Predictions from the pre-contact tick over the recorded core actions; error at the last anchor; "no motion" keeps the decision-tick pose. DiT: 8 samples, DDIM 10 steps (7,041 s on one CPU thread).

| held-out slice | n | DiT rotation, sample mean | median | closest of 8 | no-motion mean | DiT COM | no-motion COM |
|---|---|---|---|---|---|---|---|
| all | 5,473 | 36.8° | 23.2° | 21.2° | 45.5° | 3.9 cm | 7.0 cm |
| 3.8 archive | 2,835 | 31.3° | 18.5° | 17.9° | 39.9° | 3.4 cm | 6.9 cm |
| 3.8, support change | 824 | 65.3° | 62.8° | 41.4° | 87.6° | 5.9 cm | 11.0 cm |
| 3.11 play | 2,638 | 42.7° | 30.1° | 24.8° | 51.5° | 4.5 cm | 7.0 cm |
| 3.11, support change | 963 | 76.7° | 71.0° | 49.9° | 95.4° | 7.0 cm | 10.4 cm |

Support-change events (all): Brier 0.163, recall 0.33 at false-positive rate 0.027; landing face correct for the sample mean 0.67, for at least one of 8 samples 0.85 (support-change chunks only: 0.20 / 0.59 on 3.8, 0.17 / 0.53 on 3.11). Same-start ranking (siblings = recorded primitives from the same decision state, ranked by the predicted final goal error of the sample mean vs the recorded outcome): 3.8 186 groups of 5.0 — Spearman 0.23, regret 18.4°, top-1 0.39, top-3 0.83; 3.11 272 groups of 4.6 — rho 0.29, regret 21.2°, top-1 0.38, top-3 0.90. The gate decision follows from the ensemble's numbers on the same rows.

**Comparison with the historical ensemble on the same 5,473 chunks (l1_38b: 5 members, trained on the 3.8 archive's F + Fd roots only, 2.66 M ticks, never on 3.11 play; 739 s). Gate B verdict (20:37): NOT MET — on neither source, by neither criterion.** Table: `results/phase_3_12/analysis/gateB.md`.

| held-out slice | n | rotation mean: ensemble / DiT | median | closest member or sample | no motion | COM: ensemble / DiT | support-change recall | landing face correct | NLL |
|---|---|---|---|---|---|---|---|---|---|
| all | 5,473 | 29.6° / 36.8° | 13.9° / 23.2° | 24.1° / 21.2° | 45.5° | 3.28 / 3.93 cm | 0.53 / 0.33 | 0.80 / 0.67 | 21.9 / 7.3 |
| 3.8 archive | 2,835 | 24.9° / 31.3° | 11.7° / 18.5° | 20.2° / 17.9° | 39.9° | 2.86 / 3.44 cm | 0.56 / 0.33 | 0.84 / 0.72 | 17.5 / 6.8 |
| 3.8, support change | 824 | 48.8° / 65.3° | 41.8° / 62.8° | 40.5° / 41.4° | 87.6° | 4.65 / 5.87 cm | 0.56 / 0.33 | 0.51 / 0.20 | 40.0 / 11.7 |
| 3.8, no support change | 2,011 | 15.1° / 17.4° | 8.8° / 11.9° | 11.8° / 8.3° | 20.4° | 2.13 / 2.44 cm | – / – | 0.98 / 0.94 | 8.3 / 4.7 |
| 3.11 play | 2,638 | 34.6° / 42.7° | 17.0° / 30.1° | 28.3° / 24.8° | 51.5° | 3.73 / 4.46 cm | 0.50 / 0.34 | 0.76 / 0.62 | 26.6 / 7.9 |
| 3.11, support change | 963 | 62.7° / 76.7° | 60.3° / 71.0° | 52.9° / 49.9° | 95.4° | 6.07 / 6.99 cm | 0.50 / 0.34 | 0.40 / 0.17 | 54.3 / 12.6 |
| 3.11, no support change | 1,675 | 18.5° / 23.2° | 10.5° / 15.2° | 14.1° / 10.4° | 26.2° | 2.38 / 3.01 cm | – / – | 0.96 / 0.88 | 10.7 / 5.1 |

| same-start ranking | groups (mean size) | Spearman ρ: ensemble / DiT | regret (°) | top-1 | top-3 |
|---|---|---|---|---|---|
| 3.8 archive | 186 (5.0) | 0.36 / 0.23 | 12.8 / 18.4 | 0.50 / 0.39 | 0.88 / 0.83 |
| 3.11 play | 272 (4.6) | 0.31 / 0.29 | 17.0 / 21.2 | 0.45 / 0.38 | 0.86 / 0.90 |

Reading. The ensemble's member mean is more accurate than the DiT's sample mean on every slice, including the 3.11 play it never saw: support-change rotation error is 34 % higher for the DiT on the 3.8 archive (65.3° vs 48.8°) and 22 % higher on 3.11 (76.7° vs 62.7°), and the no-support-change error is 15–25 % higher; support-change recall is 0.33 vs 0.53 at similar false-positive rates; the landing face of the sample mean is right in 0.17–0.20 of support-change chunks vs 0.40–0.51 for the ensemble. Same-start ranking is worse (ρ 0.23 vs 0.36 on 3.8, 0.29 vs 0.31 on 3.11; regret 18.4° vs 12.8° and 21.2° vs 17.0°). The DiT is better only as a distribution: the closest of its 8 samples beats the closest ensemble member on most slices (21.2° vs 24.1° overall; 49.9° vs 52.9° on 3.11 support changes), at least one sample lands on the right face as often as the ensemble (0.59 / 0.53 vs 0.60 / 0.51), and its negative log-likelihood is far lower (7.3 vs 21.9 overall; 11.7–12.6 vs 40–54 on support-change chunks), i.e. the ensemble is badly over-confident where it is wrong, the DiT spreads (spread 24° vs 7°). The frozen planner scores a candidate by CVaR over members / samples, which rewards a wide spread only through the pessimistic tail, so this calibration advantage does not translate into ranking. Gate B therefore predicts no closed-loop gain from DiT-MPC; the smoke (§2.3) tests that prediction.

**Secondary ensemble baselines on the same chunks (21:21; 403 s and 406 s).** Both land next to l1_38b and all three beat the DiT on every mean-error, recall and ranking column; the model fine-tuned on 3.11 play is the best on 3.11 support changes (56.2° vs 62.7°), as the Phase 3.11b scaling study would predict, and still 20° better than the DiT there. The DiT keeps the lowest NLL of the four.

| model (5,473 chunks) | rotation, all | 3.8 support change | 3.8 elsewhere | 3.11 support change | 3.11 elsewhere | COM, all | support-change recall | landing face @1 | NLL | ranking 3.8 ρ / regret | ranking 3.11 ρ / regret |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ensemble l1_38b (anchor's; 3.8 roots F + Fd, 2.66 M ticks) | 29.6° | 48.8° | 15.1° | 62.7° | 18.5° | 3.28 cm | 0.53 | 0.80 | 21.9 | 0.36 / 12.8° | 0.31 / 17.0° |
| ensemble l1_38b_all (whole 3.8 pool, 7.18 M ticks) | 29.8° | 50.3° | 15.0° | 62.9° | 18.4° | 3.24 cm | 0.52 | 0.80 | 22.3 | 0.38 / 13.4° | 0.33 / 18.2° |
| ensemble l1_G2_s0 (fine-tuned on 3.11 play; Phase 3.11 route model) | 29.2° | 51.3° | 16.2° | 56.2° | 18.5° | 3.19 cm | 0.56 | 0.81 | 20.8 | 0.34 / 13.3° | 0.35 / 16.3° |
| DiT dit_s0 (3.8 + 3.11 play, 6.18 M training ticks) | 36.8° | 65.3° | 17.4° | 76.7° | 23.2° | 3.93 cm | 0.33 | 0.67 | 7.3 | 0.23 / 18.4° | 0.29 / 21.2° |
### 2.3 Gate C (120-scene quarter, paired vs Anchor) — FINAL 20:49: NOT VIABLE
Run: 40 jobs `p312_quarter_ditmpc312_c000..c039` (3 scenes each, seed 0, eval312 → eval311g → eval310 hyb310 with the DiTWM local predictor; 8 samples, DDIM 10 steps; 6–7 CPU workers, 17:52–20:49). Records: `results/phase_3_12/eval/quarter/ditmpc312/<scene>.json` (120 / 120, no crashes). Anchor = the FINAL311 anchor311 records of the same scenes (6-scene prefix reproduced bit-identically, §0). Table: `results/phase_3_12/analysis/closed_quarter.md`; diagnosis: `diag_quarter.md`.

| arm | records | valid | success [Wilson 95 %] | object lost | contact timeouts | support-change tasks | ID · unseen instance · unseen category | decisions / scene | planner ms / decision |
|---|---|---|---|---|---|---|---|---|---|
| Anchor-MPC (FINAL311 records) | 120 / 120 | 104 | 70 (67.3 %) [57.8, 75.6] | 17 | 17 | 13 / 37 | 24/35 · 26/37 · 20/32 | 145 | 1,067 |
| DiT-MPC (ours) | 120 / 120 | 104 | 63 (60.6 %) [51.0, 69.4] | 18 | 23 | 9 / 36 | 21/34 · 23/36 · 19/34 | 160 | 4,094 (DiT rollout 29.3 s × 9.7 calls / scene) |

Paired on the 101 scenes valid in both: DiT-MPC 60 vs Anchor 67; both succeed 56, both fail 30, Anchor-only 11, DiT-only 4; exact McNemar p = 0.12 (Holm over one contrast: 0.12); object lost 18 vs 17. **Viability rule (§0 / PLAN §8: net paired successes ≥ −5 and net lost ≤ +2): net −7 → not viable; the improvement bar (≥ +5, no more losses) is not approached.** Gate D would not have been run even without the scope decision.

**Paired failure diagnosis** (`scripts/v312/diag312.py`; same evaluator, seeds, candidate generator, route step and cost — only the local predictor differs):
- Failure classes over the 101 pairs — object lost 17 vs 18, timeout after contact 15 vs 21, no contact 2 vs 2 (Anchor vs DiT-MPC). Transitions: 5 Anchor successes became DiT timeouts and 6 became losses; 2 Anchor losses and 2 Anchor timeouts became DiT successes; 5 Anchor losses became DiT timeouts and 2 the reverse.
- Discordant pairs (Anchor-only / DiT-only / n): ID 5 / 3 / 33, unseen instance 3 / 1 / 36, unseen category 3 / 0 / 32; reorientation 6 / 2 / 41, repose 2 / 1 / 28, reposition 3 / 1 / 32; support-change tasks 6 / 3 / 36, others 5 / 1 / 65; no fixture 7 / 2 / 54, one fixture 4 / 2 / 47. No stratum favours the DiT.
- Decision accounting — new-intent decisions per scene 8.8 vs 9.5; intents chosen by the local predictor 739 vs 797, route chunks 145 vs 163 (route share 0.16 vs 0.17); ticks per scene 349 vs 389; contact ticks 88 vs 93.
- Predicted vs realised: for every executed local intent, optimism = realised best goal error in its window − the predictor's predicted best (planner units, deg + 600 × m). Anchor mean 46.5, DiT 33.0 (90th percentile 187 vs 169; under-delivered by > 10: 45 % vs 40 %): the DiT's chosen intents are less over-promised, as Gate B's likelihoods suggested. Yet progress per local intent is the same — mean 11.3 vs 11.0, median 1.9 vs 2.5, no progress at all in 45 % vs 41 % — and 17 % vs 18 % of executed local intents were predicted to make no progress and made none (the planner executed its least-bad candidate). Route chunks progress 20.4 vs 19.1 on average.
- Where the object is lost: during a local intent in 17 of 17 Anchor losses and 16 of 18 DiT losses (2 during route chunks).
- Latency: 4.1 s vs 1.1 s planner time per decision (wall 492 s vs 205 s per scene). The simulator waits for the planner, so latency does not influence any outcome here; it is a deployment cost only.

Reading: replacing the local predictor by a better-calibrated but less accurate stochastic model changed outcomes on 15 of 101 scenes, 11 of them for the worse, and did not change the failure structure — losses during executed intents and contact timeouts dominate both arms, with the same share of no-progress intents. Together with Gate B this places the bottleneck in the candidates the local planner has to choose from and in contact execution, not in the ranking signal: the same conclusion the Phase 3.7 oracle study and the Phase 3.11b data-scaling study reached from different directions.

### 2.4 Gate D — not run (dropped with the scope decision, §0.11; DiT-MPC also fails the Gate C viability rule)

### 2.5 Qualitative — world model vs simulator (done)
`results/phase_3_12/videos/wmdit.mp4` (1780×720, 75 s, 1.0×): ten held-out Phase 3.11 play segments with a support-face change (two per family group), six panels from the same start state — recorded simulator, ensemble L1 open loop on the recorded actions, four of the eight DiT samples — with the sidebar listing the settled rotation of each. Manifest `wmdit.json`. Same-scene Anchor vs DiT-MPC videos follow the smoke.

### 2.6 Gate A (implementation sanity) — PASSED 20:56
`scripts/v312/gateA312.py` on dit_s0 (`results/phase_3_12/analysis/gateA/dit_s0.json`): token round trip exact (max 0.040° / 0.000 mm / 0.0001 mm for rotation, position and approach); sampled futures contain no NaN, 0.0 % of predicted COMs lie below the support, re-sampling with the same seed deviates by 7.7e-07, 0.100 s per chunk; goal-conditioned action samples are 94.6 % feasible under the token-space workspace / motion screen, 99.2 % of starts have at least one feasible sample and 97.2 % of samples are non-trivial (median tool motion 6.0 cm); at 48 mixed sibling groups (same start, recorded support change in every group) the 8 samples land on 2.85 distinct faces on average (77 % of groups with ≥ 2), with a mean predicted support-change probability of 0.25 — multimodal, but under-predicting the change; one local-planner call costs 18.2 s on one CPU thread (24 × 8 × 10), peak RSS 8.9 GB with the data pool loaded. The 99 % token-space feasibility against the 5 feasible rounds of 750 in the DiT-Plan plumbing scene (§0.11) places DiT-Plan's infeasibility in the frozen closed-loop filters (IK walk, fixture sweep, candidate screen), not in the decoded motions themselves.
### 2.4 Gate D — not started
