# Phase 3.11b results — play-data scaling of the world model (updated in place)

Updated: 2026-11-23 12:30 CET. **Status: FINAL.** All seven models trained (GPU chain done 08:33); offline metrics FINAL for all seven;
closed loop FINAL for all seven arms (160 / 160 each; last record 12:28). No evaluator tracebacks in any p311b_ours log. The 9-hour minimum was reached at 08:52.
Qualitative: world model vs simulator results/phase_3_11b/videos/wmscale_n2.mp4 (92 s); same-scene closed loop ×0.01 / ×1 / ×100 results/phase_3_11b/videos/cmp/compare.mp4 (6 scenes, 378 s; failure labels corrected in slots 2 and 4, re-concatenated 10:46; page parts compare_p1.mp4 + compare_p2.mp4).
Page builder: scripts/v311b/site311b.py → results/phase_3_11b/artifact/index.html (published after the queues went idle; URL in HANDOFF_311b.md).
Design, hypotheses and decision rules: PLAN_311b.md (registered 23:58, before any result).
Generated tables: results/phase_3_11b/analysis/scale311b.md (from `scripts/v311b/anal311b.py`); figure results/phase_3_11b/figures/scale311b.png.

## Method in one paragraph
The world model (L1, GeomWM31: 5-member ensemble; input = object, tool and robot state, fixture box, tool action for one 0.1 s tick; output = the
next state) is trained from scratch with the unchanged Phase 3.8 recipe on nested uniform random subsets of the 7.18 M-tick Phase 3.8 play pool.
×1 = 1 % (≈ 72 k ticks); ×100 = the whole pool (= `l1_38b_all`). Offline it is scored on (i) held-out shards of the same pool, (ii) held-out
Phase 3.11 play (another scene and executors; 74 of 300 segments change the support face), (iii) ranking of sibling actions from the same start.
In closed loop, Ours (hierarchical MPC, H-G2) uses the ladder model for both its local MPC and its route imagination; everything else is fixed.

## Offline results (final for the listed models)
Rotation errors are free-running (the model feeds back its own predictions) and measured on the object; "contact" = windows where the tool touches the object.

| world model | training ticks (loaded) | in-distribution, contact windows: rotation error after 10 / 20 ticks (°) | in-distribution, all windows, 20 ticks: rotation (°) / position (cm) | held-out Phase 3.11 play: support change median / mean (°) | elsewhere mean (°) | ranking ρ / top-1 regret (°) |
|---|---:|---:|---:|---:|---:|---:|
| ×0.01 (20 episodes, 16 objects, 11 tools) | 874 | 19.8 / 32.1 | 26.5 / 3.29 | 108.6 / 107.8 | 54.8 | 0.148 / 26.0 |
| ×1 (1,671 episodes, 36 objects, 37 tools) | 69,632 | 12.6 / 19.8 | 14.8 / 1.80 | 48.5 / 53.8 | 34.3 | 0.303 / 22.9 |
| ×0.1 | 7,015 | 16.9 / 25.4 | 18.9 / 2.25 | 77.1 / 81.6 | 39.3 | 0.323 / 21.3 |
| ×2 | 143,483 | 11.3 / 17.5 | 13.6 / 1.68 | 40.8 / 53.8 | 29.9 | 0.293 / 20.3 |
| ×0.5 | 35,486 | 13.5 / 20.1 | 15.5 / 1.92 | 59.4 / 59.6 | 35.8 | 0.295 / 22.6 |
| ×10 (16,977 episodes) | 709,038 | 10.7 / 16.2 | 12.2 / 1.46 | 44.6 / 51.3 | 26.9 | 0.364 / 18.4 |
| ×100 (`l1_38b_all`) | 7,179,787 | 10.2 / 15.4 | 12.1 / 1.41 | 37.8 / 47.0 | 25.7 | 0.402 / 15.2 |
| reference: `l1_38b` (2.66 M, fixture-leaning play) | 2,657,773 | 10.5 / 15.8 | 12.1 / 1.44 | 41.9 / 47.6 | 25.7 | 0.408 / 17.4 |
| reference: `l1_G2_s0` (l1_38b fine-tuned on Phase 3.11 play) | – | 11.3 / 16.7 | 12.8 / 1.50 | 22.2 / 39.0 | 26.5 | 0.358 / 18.0 |
| no motion | – | 12.1 / 16.8 | 16.7 / 3.21 | 90.1 / 89.3 | 32.0 | – |

Reading (all seven sizes, final):
- In-distribution errors fall monotonically with data at every size (contact windows, 20 ticks: 32.1 / 25.4 / 20.1 / 19.8 / 17.5 / 16.2 / 15.4° for
  ×0.01 / ×0.1 / ×0.5 / ×1 / ×2 / ×10 / ×100). On held-out Phase 3.11 play the error on segments without a support change also falls monotonically
  (54.8 / 39.3 / 35.8 / 34.3 / 29.9 / 26.9 / 25.7°). Support-change error falls steeply up to ×1 and then noisily (median 108.6 / 77.1 / 59.4 / 48.5 / 40.8 /
  44.6 / 37.8°; mean 107.8 / 81.6 / 59.6 / 53.8 / 53.8 / 51.3 / 47.0°; 74 segments, so ± 5° differences are within noise).
  H1 (registered: monotone decrease of val38 contact error at 10 / 20 ticks and play311 support-change error): met for val38 and for the support-change
  mean (non-increasing; ×1 = ×2), not strictly for the support-change median (×2 < ×10). Flattening (a decade that changes val38 contact h20 error by < 5 %
  relative): ×10 → ×100 (16.2 → 15.4°, −4.9 %).
- Ranking of sibling actions is not monotone in data: ρ 0.15 / 0.32 / 0.30 / 0.30 / 0.29 / 0.36 / 0.40 and top-1 regret 26.0 / 21.3 / 22.6 / 22.9 / 20.3 / 18.4 / 15.2°
  (117 groups). H2 (ranking scales) holds only coarsely: ×0.01 is clearly worst, ×100 best, the middle is flat. As expected, ρ stays ≤ 0.40 even at ×100.
- In-distribution error saturates earlier: contact-window 20-tick error 19.8 (×1) → 16.2 (×10) → 15.4° (×100), all-window 14.8 → 12.2 → 12.1°.
- On in-distribution contact windows, the ×1 model is still worse than predicting no motion after 20 ticks (19.8 vs 16.8°); ×10 and ×100 beat it (16.2°, 15.4°), but only marginally.
  Most contact windows rotate the object little, so no motion is a strong baseline there.
- Adding Phase 3.8-style data does not substitute for data from the evaluation scene: `l1_G2_s0` (fine-tuned on Phase 3.11 play) has the lowest
  support-change error (22.2°) although ×100 has 2.7× more pool data than its base model.

## Closed loop (160 FINAL311 scenes, seed 0; validity rule of Phase 3.11) — FINAL
**Conclusion: only the smallest model (×0.01, 874 ticks) clearly hurts the planner; from ×0.1 (7,015 ticks) to ×100 (7.18 M ticks) success is flat at 56.5–60.3 %.
The registered hypothesis H3 (more data → better control) is not supported.**

| arm | records | valid | success [Wilson 95 %] | lost object | support-change tasks | ID · unseen instance · unseen category | worker-hours |
|---|---:|---:|---:|---:|---:|---|---:|
| Ours, ×0.01 world model (874 ticks) | 160 / 160 | 136 | 70 (51.5 %) [43.1, 59.7] | 28 | 6 / 40 | 23/46 · 25/45 · 22/45 | 23.3 |
| Ours, ×0.1 world model (7.0 k) | 160 / 160 | 137 | 82 (59.9 %) [51.5, 67.7] | 23 | 11 / 42 | 22/44 · 33/48 · 27/45 | 13.3 |
| Ours, ×0.5 world model (35.5 k) | 160 / 160 | 138 | 78 (56.5 %) [48.2, 64.5] | 20 | 7 / 40 | 21/46 · 28/47 · 29/45 | 12.3 |
| Ours, ×1 world model (69.6 k) | 160 / 160 | 137 | 79 (57.7 %) [49.3, 65.6] | 21 | 10 / 41 | 24/45 · 28/47 · 27/45 | 21.9 |
| Ours, ×2 world model (143 k) | 160 / 160 | 136 | 82 (60.3 %) [51.9, 68.1] | 16 | 10 / 39 | 22/45 · 30/46 · 30/45 | 14.9 |
| Ours, ×10 world model (709 k) | 160 / 160 | 134 | 78 (58.2 %) [49.7, 66.2] | 20 | 8 / 39 | 23/45 · 30/46 · 25/43 | 21.9 |
| Ours, ×100 world model (7.18 M) | 160 / 160 | 133 | 80 (60.2 %) [51.7, 68.1] | 18 | 6 / 38 | 22/45 · 30/46 · 28/42 | 21.1 |
| reference: Ours as registered (l1_38b local + l1_G2_s0 imagination), same 160 scenes | 160 | 134 | 85 (63.4 %) [55.0, 71.1] | 21 | 10 / 39 | 25/44 · 32/47 · 28/43 | 12.2 |
| reference: historical anchor, same scenes | 160 | 135 | 85 (63.0 %) [54.6, 70.6] | 18 | 10 / 39 | 28/45 · 31/46 · 26/44 | 9.9 |

Worker-hours differ between arms mostly through a few long scenes (e.g. one ×0.01 scene ran 3.5 h); they are not a cost of the model itself.

Paired on common valid scenes (exact McNemar). Registered contrasts (Holm over two):
- ×10 vs ×1: 77 vs 77 of 133 (13 / 13 discordant, p = 1.0, Holm 1.0).
- ×100 vs ×10: 80 vs 78 of 133 (11 / 9, p = 0.82, Holm 1.0).
**H3 verdict: not supported.** Net differences are 0 and +2 scenes against the registered bar of ≥ 5 net scenes and Holm p < 0.05.

Secondary (each vs ×100 and vs the registered configuration; not corrected for multiplicity):

| arm | vs ×100: pairs, successes, discordant, p | vs registered Ours: pairs, successes, discordant, p |
|---|---|---|
| ×0.01 | 129: 67 vs 78, 10 / 21, p = 0.07 | 129: 66 vs 84, 9 / 27, **p = 0.004** |
| ×0.1 | 131: 80 vs 79, 13 / 12, p = 1.0 | 132: 80 vs 83, 12 / 15, p = 0.70 |
| ×0.5 | 131: 74 vs 80, 6 / 12, p = 0.24 | 132: 74 vs 84, 11 / 21, p = 0.11 |
| ×1 | 132: 77 vs 79, 13 / 15, p = 0.85 | 132: 77 vs 84, 10 / 17, p = 0.25 |
| ×2 | 131: 79 vs 80, 12 / 13, p = 1.0 | 131: 79 vs 84, 12 / 17, p = 0.46 |
| ×10 | 133: 78 vs 80, 9 / 11, p = 0.82 | 132: 77 vs 84, 9 / 16, p = 0.23 |
| ×100 | – | 132: 79 vs 84, 7 / 12, p = 0.36 |

- Descriptive logistic trend of success on log10(data factor) over all 951 valid ladder records: +0.07 per decade (SE 0.05, p = 0.21).
  (numpy Newton–Raphson fit in anal311b.py; statsmodels is not installed.)
- Lost objects fall weakly with data (28 → 23 → 20 → 21 → 16 → 20 → 18); only ×0.01 stands out.
- Every ladder arm is 3–12 scenes below the registered configuration (63.4 %), none significantly except ×0.01. The registered configuration differs in
  two ways: its local MPC uses `l1_38b` (Phase 3.8 hold-out model) and its route imagination uses `l1_G2_s0`, fine-tuned on Phase 3.11 play of this
  scene family. ×100 vs registered (79 vs 84, p = 0.36) therefore bounds the value of that fine-tuning plus model choice at ≈ 5 scenes, not significant.

Interpretation (hypothesis, not tested here): with 874 ticks the method still solves 52 % of valid scenes, so many tasks are carried by the
proposal generator, the macro-model route score, the screen and the executor; a poor world model shows mainly as more lost objects and fewer
successful support changes (6 / 40). Beyond ≈ 7 k ticks the closed loop is limited by something other than the amount of same-distribution play.
One seed: Phase 3.8 measured 38–51 of 360 trials changing outcome between seeds, so differences of a few scenes are within seed noise.

## Qualitative: world model vs simulator (results/phase_3_11b/videos/wmscale_n2.mp4, 92 s, 1.0×)
Ten held-out Phase 3.11 play segments, two per family group (edge flip, yaw arc, tool pivot, hand pivot, push), support changes first, so all ten
change the support face. One push-group segment (a poke) was skipped because its executor does not start from the logged state; the rule is fixed
before rendering and independent of every model. Six panels from the same start state: the recorded simulator execution and
the five models ×0.01 … ×100 each driving the same executor on its own predictions (rendered kinematically; labelled PREDICTED). Sidebar: measured and
predicted settled rotation with errors. Examples: a yaw-arc that tips the object 89°: errors 134 / 167 / 58 / 12 / 5° for ×0.01 / ×0.1 / ×1 / ×10 / ×100;
a hand pivot of 93°: 162 / 29 / 7 / 1 / 11°; an edge flip of 177°: every model predicts ≤ 62° (errors 178–179°); two slides that end on another
face (90°, 179°): errors 44–176° for every model. Median error over the ten segments: 116 / 80 / 71 / 60 / 66° for ×0.01 / ×0.1 / ×1 / ×10 / ×100 (ten segments: illustrative only),
but the largest flips stay unpredicted at every data size — consistent with the offline table (error 38–47° on support changes even at ×100).

## Limitations and coverage audit (11:58)
- **Coverage.** Recomputed from the play index files with the trainer's sha256 rule (episode counts match the training logs). The `objects: 36` field in
  every subset.json is the model's object vocabulary (registered per shard directory before episodes are filtered), not coverage. Real coverage:
  ×0.01 16 objects / 11 tools; ×0.1 36 / 35; ×0.5 and larger 36 / 37; every size has 0- and 1-fixture episodes.
- **Panel objects are mostly in the play pool.** The 160 scenes use 37 objects and 45 tools (109 grasps); 34 of the 37 objects and 36 of the 45 tools occur
  in the Phase 3.8 play pool, including 21 of the 24 objects of the "unseen category" stratum. The strata come from the planner's object split; for the
  world model they do not mark unseen objects. The ablation measures data quantity on mostly familiar objects, not generalization to new ones.
- One training seed per size, one evaluation seed; the ladder is nested. Fixed recipe (4,000 steps at every size): small sets are trained for many
  epochs, large sets possibly under-trained. ×100 is the whole archive (disk prevents more play). The macro model is fixed.
- The panel is previously evaluated (FINAL311 third); this is an ablation, not a new generalization claim.
