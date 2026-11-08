# Phase 3.2 report — physically grasped tools at scale (17 tool categories, affordance-diverse grasps, 15 objects, 8 constraint types)

Updated 2026-11-08 17:45 CET. **Status: MATRIX FINAL (1,176/1,176 trials per condition, 17:32); controls and videos RUNNING.** Branch nov_5_contact_graph_2_13; evaluator commits aa2cde1 (far-end working-part rule) + 59160c0 (acquisition nest parked after transport). Companion documents: `PLAN_32.md` (hypotheses, frozen design), `RESULTS_32.md` (every table, auto-built from the records by `scripts/v32/page32.py`), `attachment_ablation_sr_32.csv`, `RUN_LOG_32.md` (timestamped decisions), `HANDOFF_32.md` (resume commands), artifact page https://claude.ai/artifact/8NyTxdxm7C8KKV5gpVCEvk.

## 1. Question and hypotheses
Phase 3.1 showed, on 3 tools, that holding the tool physically (pad friction only; it can slip, turn in the fingers and drop) costs no measurable closed-loop success against a tool frozen to the gripper (−1.8 pp, n.s.). Phase 3.2 asks whether that holds at scale: many tool categories, grasps that use either end of the tool (including unconventional ends, e.g. a spoon used by its handle end), 15 target objects and 8 environment-constraint types. Pre-registered hypotheses (PLAN_32):
- **H1 (attachment):** physical grasp costs ≤ 5 pp against the frozen tool on the same trials (rejected if the paired Δ < −5 pp with a 95 % interval excluding −5).
- **H2 (grasp family / affordance):** held-out grasp families lose success against seen grasps of the same tool on identical scenes; unconventional-end grasps succeed less often than conventional ones.
- **H3 (retention):** drops concentrate in heavier / longer tools.

## 2. Method in plain language
- **Tools.** 23 YCB candidates screened with one declared inclusion rule (≥ 3 physically stable grasp clusters in ≥ 2 grasp families). **17 included**: fork, spoon, knife, spatula, power drill, scissors, large marker, adjustable wrench, Phillips and flat screwdrivers, hammer, mustard bottle, mug, padlock, windex bottle, toy-airplane bolt, cup. Excluded by the rule: banana, skillet lid, three spring clamps, bleach cleanser (no two-finger hold after closing, or too wide).
- **Grasp synthesis with explicit affordances.** Per tool a category prior names the conventional working end (labelled supervision). Five families: T-handle / A-handle (transverse / axial on the handle → conventional end faces the object), T-head / A-head (on the working part → the *other* end becomes the tip, an unconventional affordance), T-mid (middle, both ends exposed). 1,600 proposals per tool → geometric screens → 128 physical screens (acquire, hold, transport, 1/2/5 N loads at the exposed end, 0.05-0.2 N m torques) → clusters → bank of ≤ 14 grasps; one whole family per tool is held out (windex: no held-out family, one stable family only). One grasp-synthesis figure per tool (page §Grasp synthesis).
- **Contacts from the realized grasp.** The planner's working end is the tool end farther from the TCP in the measured grasp ("far_end" rule, added before any evaluation), so head grasps really push with the handle end.
- **Play and model.** 51 goal-free play runs (3 per tool, 15 objects, 8 constraint types rotating; 607k ticks) train **W32**, the Phase 3.1 world model architecture (predicts object pose and tool-in-hand pose), from scratch.
- **Evaluation (the method):** W32 + goal-conditioned MPC (24 contact-screw candidates from the measured tool geometry, ranked by W32-predicted goal error plus a retention-risk term). Task: reorientation, reposition, repose; success = 30° / 3 cm criterion with 3 settled ticks AND tool retained. Each trial branches from one saved post-transport state into **physical** (dynamic tool held by friction) and **frozen** (tool welded, ablation) → paired by construction. Matrix: 98 grasp cells × 12 trials = **1,176 trials per condition**; seen grasp j and held-out grasp j of a tool share identical scenes (paired seen-vs-held-out comparison). The acquisition nest is parked below the table after transport (fixed 11:59; 111 earlier trials re-run).

## 3. Key results (final matrix, RESULTS_32 §4)
| condition | seen grasps | held-out grasp families | all |
|---|---|---|---|
| physical grasp, SR over valid trials | 209/423 = 49.4 % [44.7, 54.2] | 180/372 = 48.4 % [43.4, 53.5] | **389/795 = 48.9 %** [45.5, 52.4] |
| frozen tool (ablation) | 215/417 = 51.6 % [46.8, 56.3] | 217/382 = 56.8 % [51.8, 61.7] | **432/799 = 54.1 %** [50.6, 57.5] |
| paired physical − frozen (both valid) | −2.1 pp [−6.3, +2.1] on 379 pairs, McNemar p 0.39 | −7.4 pp [−12.2, −2.7] on 337 pairs, p 0.003 | **−4.6 pp [−7.8, −1.5] on 716 pairs, p 0.005** |
| end-to-end over requested | physical 305/612, frozen 313/612 | physical 266/564, frozen 310/564 | physical 571/1,176 = 48.6 %, frozen 623/1,176 = 53.0 % |

Acquisition failures 70/1,176 (identical in both conditions by construction; drill 17, spatula 10, marker 9). Invalid starts (pre-registered rule: object drifted before the first contact, or the goal within 1.5 tolerances after settling): 311 physical / 307 frozen, balanced across conditions.

- **The physical grasp now costs a small but significant amount: −4.6 pp on 716 paired trials.** H1 is *not* rejected by its pre-registered rule (the interval [−7.8, −1.5] includes −5), but the cost is no longer zero as in Phase 3.1 (−1.8 pp on 282 pairs, 3 tools). Of the 83 trials only the frozen tool solved, **39 end in a drop** and 44 keep the tool but miss the goal (in-hand slip shifts the contact); the physical grasp solves 50 trials the frozen tool fails.
- **Where the cost sits.** Held-out families −7.4 pp, seen −2.1 pp. Task families: reorientation −8.0 pp, reposition −4.5, repose −0.4 (repose is low in both, 23-25 %). Per tool the largest paired deficits are drill −20.0 (25 pairs), wrench −18.0, mustard bottle −13.2, marker −12.9; scissors (+13.6) and spoon (+6.2) favour the physical grasp. Per tool differences are not individually tested.
- **H2: no held-out-family deficit.** On 304 identical scenes with both grasps valid, seen 49.0 % vs held-out 47.0 % (Δ +2.0 pp [−3.6, +7.6], p 0.56). In Phase 3.1 the held-out deficit was 16-17 pp, mostly one bad wrench grasp; with 17 tools and affordance-explicit families it disappears. **Unconventional ends are not worse:** A-head (handle end as tip) 56.5 % vs A-handle 53.0 %; T-head 47.2 % vs T-handle 42.7 %; T-mid 52.6 % (physical). In the frozen ablation the head and handle families are within 1.5 pp of each other (A-head 60.0 vs A-handle 61.4 %; T-head 51.6 vs T-handle 50.8 %).
- **H3 not supported.** Drops: 119/795 valid physical trials (15 %). Per-tool drop rate does not correlate with estimated mass (Spearman ρ = 0.04, 17 tools), length (−0.33) or mass × length (0.00). Highest drop rates: mug 15/48, mustard bottle 15/42, drill 10/26, but also the light marker 12/34 (11 g) and wrench 12/51 (27 g): the grasp's geometry (round handles, narrow contact) matters more than the load.
- **World model (RESULTS_32 §3).** W32 object prediction at h10 on contact windows: 8.7° / 1.1 cm. Tool-in-hand head: on the 30.7 % of windows with a real slip it is slightly better than the constant-relative baseline (h10 7.83 mm / 8.15° vs 8.60 mm / 8.83°), on no-slip windows worse (0.90 / 0.68 vs 0.39 / 0.37). The W32-vs-simulator clip shows 14 free-running 40-tick windows, one per tool.
- **Controls** (pre-registered aux subset, physical): _running; filled in when complete._

## 4. Failures and limits
- Simulation only (ManiSkill 3 / PhysX CPU, xArm7 + UFACTORY gripper, pad friction 2.0, convex-decomposed tool collision, no compliance, tool masses from library density × hull volume, labelled estimates).
- Invalid starts are 26 % of requested trials (mainly objects that move before the first contact in constraint scenes, and goals that the settled start already nearly meets). Balanced across conditions, but they shrink the effective sample.
- The play data were collected with the acquisition nest present (mapped as table contact); evaluation and all videos have it parked.
- Windex bottle has no held-out family (one stable family); the marker has 2 held-out grasps. The drill acquires poorly (17 of 72 acquisitions failed, mostly grasp :003) and has the smallest valid sample.
- The control subset is trials k ∈ {0, 4, 8} of every cell (a quarter); PLAN_32 says "a sixth" — the job builder reused the Phase 3.1 subset rule. Stated here, not changed.
- The 15 objects are the Phase 2.8 training objects (all seen in play); constraint recipes are disjoint between play and evaluation. No unseen-object or unseen-tool claim is made.

## 5. Next steps
1. **Retention-aware grasp choice.** 39 of 83 lost trials are drops and drop rate follows grasp geometry, not mass: score bank grasps by predicted retention under the task's expected contact wrench (acquisition screens already measure hold under 1-5 N) and pick per trial.
2. **In-hand slip in the planner.** 44 losses keep the tool but the contact shifts; W32's tool-in-hand head barely beats a constant pose. Re-estimate the realized grasp after each contact (measured tool pose) before re-planning — a measurement update rather than a better predictor.
3. **Unseen tools.** Unconventional ends work as well as conventional ones here; the next decisive test is held-out tool categories (no play data for the category).

## 6. Reproduction
See HANDOFF_32.md (all jobs through scripts/guard; resumable from the records on disk). Matrix: `python3 scripts/v32/jobs32.py --ctrl w32` then the queue on jobs/p32_eval_w32.txt; results: `python3 scripts/v32/page32.py`.
