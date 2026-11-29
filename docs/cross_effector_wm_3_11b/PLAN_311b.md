# Phase 3.11b — How much play data does the world model need? (plan, registered before any result)

Updated: 2026-11-22 23:58 CET. Status: registered; training and evaluation launched 23:57. Branch nov_5_contact_graph_2_13 at 4e6b0a41 (uncommitted working tree, as Phase 3.11).

## Question
Does the tick-level world model (L1: state + tool action → next object/tool state, one 0.1 s control tick per transition) become more accurate,
and does our controller become better, when it is trained on more goal-free play data? Requested by the user on 2026-11-22: data ×0.01, ×0.1,
×0.5, ×2, ×10, ×100, on one third of the largest previous benchmark, with our method, quantitative and qualitative, ≥ 9 h.

## Data ladder (implementation fact)
- Pool: the Phase 3.8 play archive that trained `l1_38b_all` (collectors A, B, C, D, E, E2, Ep, Ep2, F, Fd; 908 play contexts; 7,179,787 ticks;
  171,886 episodes; 37 tools, 36 objects; in-domain tools and targets only).
- Reference ×1 = 1 % of the pool (≈ 72 k ticks ≈ 2 h of simulated play). The six requested factors then all exist as real data:
  ×0.01 (0.01 %), ×0.1 (0.1 %), ×0.5, ×1, ×2, ×10 (10 %), ×100 (the whole pool). A larger ×1 would make ×100 exceed the data on disk; this
  choice was made by the agent and is logged here. For orientation: the historical L1 `l1_38b` used by the anchor was trained on 2.66 M ticks (≈ ×37).
- Subsets are nested and uniform over episodes: episode kept iff sha256('scale311b|dir|file|key') / 2^256 < fraction (`scripts/v311b/train311s.py`),
  so ×0.1 ⊂ ×0.5 ⊂ … and every subset spreads over all contexts, collectors, tools and objects (×0.01 = 874 ticks, 20 episodes, 11 tools).
- Training: unchanged Phase 3.8 recipe (GeomWM31, 5 members × 512 × 3, 4,000 steps, batch 256, lr 1e-3 cosine, seed 0), from scratch, the loader's
  20 % shard-level validation split excluded from training. Same number of gradient steps at every size (so small sets are seen many times; this is
  the fixed-recipe answer, not a per-size tuned one). ×100 = `l1_38b_all` itself (same recipe and data; reused, not retrained).

## Metrics (frozen)
Offline (`scripts/v311b/wmoff311b.py`), for every ladder model plus references `l1_38b` (historical) and `l1_G2_s0` (the fine-tuned L1 Ours uses):
1. **In-distribution multi-step error (val38):** free-running object rotation / position error after 1, 5, 10, 20 ticks on the pool's validation
   shards (never trained on by any ladder model), contact ticks and all ticks, 1,024 windows, with the no-motion baseline.
2. **Transfer to Phase 3.11 play (play311):** the Phase 3.11 offline gate set — 300 held-out segments (74 with a support-face change), recorded
   actions replayed open loop from the first tick; settled rotation error at the segment end (median / mean), support changes vs elsewhere.
3. **Ranking (rank311):** 117 same-start sibling groups; Spearman ρ between predicted and measured rotation magnitude and top-1 regret.
Closed loop (`scripts/v311b/eval311s.py`): **Ours** (ours311 = H-G2 hierarchical MPC) with L1 replaced in both places (MPC36 local planner and
route-level imagination) by the ladder model; macro model L2, proposal pool, gate, caps, success gate unchanged; fix311 on (no evaluator crashes).
Panel: a stratified third of FINAL311 (`THIRD311b_ids.txt`: 160 scenes = 1/3 of every stratum × task family; ID 54, unseen-instance 53,
unseen-category 53), seed 0. FINAL311 is a *previously evaluated* panel: this is an ablation, not a new benchmark claim. Primary quantity: settled
full-task success on valid trials; also object loss and support-change (face) tasks. References on the same 160 scenes (existing records):
ours311 as registered (l1_38b local + l1_G2_s0 imagination) and the historical anchor.

## Hypotheses and decision rules (registered)
- **H1 (offline accuracy scales with data):** val38 contact-tick rotation error at 10 and 20 ticks and play311 support-change error decrease
  monotonically from ×0.01 to ×100. We report the slope per decade and where the curve flattens (a decade that changes the error by < 5 % relative).
- **H2 (ranking scales):** ρ increases / regret decreases with data. Expected failure mode (Phase 3.8/3.11 evidence): ranking stays poor (ρ ≈ 0.1–0.4)
  even at ×100, because tip outcomes are bimodal.
- **H3 (control scales):** closed-loop success increases with data. Two pre-specified paired contrasts on the 160 scenes (exact McNemar, Holm over 2):
  (a) ×10 vs ×1, (b) ×100 vs ×10. "More data helps control" requires ≥ +5 net discordant scenes and Holm p < 0.05 in that decade; all other
  levels are descriptive (a logistic trend of success on log10(data) is reported as a secondary analysis). One seed: differences under ≈ 10 scenes
  are within the seed-to-seed variation measured in Phase 3.8 (38–51 of 360 trials change outcome between seeds).
- Expected failure modes: ×0.01 / ×0.1 models produce unstable imagined rollouts (very long or wrong routes, more object losses); the controller may
  be partly insensitive to L1 because MPC36 also uses short horizons and the L2 is unchanged.

## Qualitative outputs (planned)
1. World model versus simulator: the same held-out play segments (support changes first; selection independent of the models) replayed by the
   simulator and imagined by ×0.01, ×1, ×10 and ×100, side by side, 1.0×, predicted poses labelled PREDICTED.
2. Same-scene closed-loop clips of Ours with ×0.01 / ×1 / ×100 world models (scenes chosen by a fixed rule before viewing outcomes), with sidebar.

## Resume (power loss)
- GPU chain (skips finished models, re-appends jobs idempotently, restarts the queues): `scripts/guard/launch.sh g311b_chain 12G --env opman_gpu -- bash scripts/v311b/chain311b.sh`
- CPU queues (records / outputs on disk are skipped): `scripts/guard/launch.sh q311b_eval 1G -- python scripts/guard/queue.py jobs/q311b_eval.txt --parallel 11 --global-prefix p311b --min-free-gb 5`
  and the same with `q311b_off` / `jobs/q311b_off.txt`. A job interrupted mid-scene is marked done by the queue; rerun with a fresh job list
  (`python scripts/v311b/mkjobs311b.py <arm>` after removing the arm's lines, or a `_r` copy) — finished scene records are never recomputed.
