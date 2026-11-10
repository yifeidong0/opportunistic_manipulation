# Phase 3.5 report — contact-mode control, graph-guided learning and tool/grasp selection under a rigid tool attachment

Status: **IN PROGRESS** — final controller frozen 16:40; core and selection runs in progress (counts below say what is complete). Updated 2026-11-10 17:15 CET. Branch `nov_5_contact_graph_2_13`.

## 1. Question

Does fixing the tool-to-gripper transform (no grasp acquisition, no in-hand slip) and adding (a) a contact-closed tipping skill with measured mode verification, (b) graph-guided play collection with failure-boundary practice, (c) a world model and a skill-outcome model trained on that play, and (d) learned tool/grasp selection over a 47-tool catalog, improve manipulation success over the Phase 3.3 controller on the broad historical core (1,039 trials, 20 tools, 36 objects, 0 or 1 fixture)? Two pre-declared hypotheses (PLAN_35.md): H1 final controller > legacy baseline on the core; H2 learned TG selection > universal fixed configuration on the selection suite.

## 2. Method

See METHOD_35.md for the full specification. In short: a rigid attachment at reset (SAPIEN drive lock, tool–gripper collisions off, rotational-inertia floor 1e-3 kg m²; v2 after a measured angular-drift problem in v1), the Phase 3.3 planner a1 with W32 as the legacy baseline (`a1f`), the tipping skill `tip35` (navigate → seek contact → drive to a blocker → verify pivot → rotate with measured angular progress and force regulation → release → settle), the play collector `play35` with arms U / G (G0c continuation) / GB (G0c + teacher and on-policy branches), the world models W35 (GeomWM31 architecture, from scratch on the rigid-tool play; matched U/G/GB variants), the skill-outcome model O35, and the selectors (universal fixed, bin-fixed, random, geometry, learned T/G/TG from V35).

## 3. Results

Conclusion so far: **no controller variant built in this phase beats the legacy baseline on development data, and the matched core comparison is level** (195 trials in: 101 vs 101). The world models trained on rigid-tool play predict better than the legacy W32 on the same held-out data, but that prediction gain did not turn into control gain on the development matrix.

### 3.1 Legacy baseline on the broad core (complete)
`a1f` (Phase 3.3 a1 under the rigid attachment): **548/1,039 = 52.7 % [49.7, 55.8]**. By stratum: reposition 319/360 = 88.6 %, yaw reorientation 139/180 = 77.2 %, yaw repose 44/180 = 24.4 %, face reorientation 37/160 = 23.1 %, face repose 9/159 = 5.7 %. Invalid starts 119 (object moved before any contact), mount drift above 2 mm / 2° in 46 episodes (max 4.3°). Face-change failure taxonomy (measured tilt from the logs): no tip (< 20°) and partial tilt (20–60°) make up about 40 % of the failures, object lost ~15 %, TCP out of the workspace ~13 %, tipped onto the wrong face / not settled ~15 %, fell back ~4 %.

Physics classes of the 319 face tasks (geometry only): push-tippable 98 (a1f 28.6 %), blocker in the fall direction 45 (30.4 %), too flat to tip by pushing at μ = 0.6 168 (4.5 %), 180° flips 8 (0 %). Over half of the face tasks cannot be solved by pushing at all; they need a blocker that the scene rarely provides in the right direction, or a lever.

### 3.2 Contact-closed tipping skill (development matrix, 288 cells; 75 face cells)
Teacher gate: repeated complete support → rotate → release → settle sequences with settled face changes on three contexts across seeds (table-edge pivots; one blocker context 1/3). Five tuning iterations on the 44 push-tippable face cells (baseline a1f 31/44): 23 → 31 → 31 → **32** → 28 (the fourth iteration is kept). The skill alone produced 17–18 measured settled face changes in 44 cells; the MPC's arc candidates already perform table-edge tipping about as well. Skill-first on every face cell is worse than the MPC (119/224 vs 132/224, p 0.007); the class-gated controller `t35` is level (172/288 vs 171/288, discordant 8/7). Blocker-assisted driving (t35m) 1/8 vs 4/8; the alignment chain for flat objects with a fixture elsewhere (t35a) 2/15 vs 5/15 (pivot verified in 4/15, both successes among those). Confirmation set (105 new face tasks, 30 other objects): a1f 42/105 = 40.0 %; t35 (pending remainder) level on the common tasks so far.

### 3.3 Collection and world models
Play (12 contexts × 3 arms, 12,000+ charged ticks each, every counterfactual branch and settle tick charged): see RESULTS_35.md §4 for nodes / edges / face changes per 1,000 ticks. Matched held-out evaluation (96,345 ticks, 42,247 in contact, never trained on): contact-window free-running rotation error at 10 ticks — no-motion 9.7°, legacy W32 11.9°, W35u 9.3°, W35g 9.7°, W35gb 9.9°, pooled W35 8.8° (COM 1.20 cm vs 1.79). Uniform play gave the best single-arm model at matched ticks; the teacher/boundary arm the worst. a1f with W35gb on the development matrix: 167/288 vs 171/288 (p 0.70); a1f with the pooled W35: post-freeze ablation (pending).

### 3.4 Skill outcome model O35
882 tip35 attempts (777 play teacher branches, 105 development attempts): leave-one-object-out AUC 0.67 (settled face change), 0.68 (complete sequence), 0.68 (contact loss); face-change base rate 5.6 %. Usable as a weak prior, not as a gate (the offline gate table shows an oracle tick-0 gate would add +0.6 pp).

### 3.5 Final controller on the core (H1) — in progress
Paired t35 vs a1f on the common trials completed so far: see RESULTS_35.md §1 (updated hourly). Final numbers, intervals and the Holm-adjusted p are filled in when the run completes.

### 3.6 Tool/grasp selection on the broad suite (H2) — in progress
V35 (geometry features, fitted on the 288 development outcomes of the frozen controller): task-level leave-one-tool-out AUC 0.77, but within-task configuration ranking AUC 0.31 (leave-one-tool-out) / 0.64 (leave-one-object-out) — the model predicts which tasks are hard, not which configuration is better for a task. Arms fixed / random / geometry / learned TG run in salted-hash task order; completed counts and paired tests in RESULTS_35.md §4b.

## 4. Failures and limits
- The rigid attachment is an idealization; v1 of the lock drifted in rotation under impact for slender tools and was replaced by v2 (rotational-inertia floor) before any frozen result; residual drift above 2° in 4.4 % of core episodes is reported, not hidden.
- The skill's remaining failure classes: objects that do not rotate under 25 N (plant container, rattle), TCP leaving the workspace during the turn-in-place, contact lost when the object accelerates, and the MPC losing a displaced object after a hand-back.
- Flat objects (53 % of core face tasks) are not solvable by pushing; blockers in the fall direction exist in 14 % of face tasks; the yaw-alignment chain is slow (150–200 ticks) and fragile; scoop/lever skills were not enabled (no physical gate passed).
- Graph-guided and boundary collection did not improve prediction at matched ticks; the teacher rarely completes a tip from arbitrary play states (2.9 % complete sequences in play).
- Selection: the dev set (6 tools × 4 grasps × 6 objects) cannot teach configuration ranking; results for arms beyond the primary four are partial.

## 5. Next
1. Lever / wedge family with a validated collision probe for the 168 flat face tasks: it is the only route to the 80 % target without relocating fixtures.
2. Treat the blocker as a planning target: choose the tipping axis among the goal-consistent options and the fixture jointly, with the MPC's own arc candidates pivoting about the verified fixture contact (the two successes of the alignment chain happened exactly when a pivot was verified).
3. Replace W32 by the pooled W35 in the planner only if the post-freeze ablation shows a gain on the development matrix; otherwise keep the better WM for proposal screening only.

## 6. Related work

- Chavan-Dafle et al., "Extrinsic dexterity: in-hand manipulation with external forces", ICRA 2014, doi 10.1109/ICRA.2014.6907062 — pivoting against the environment; here the environment is a blocker for the object, the tool is rigid.
- Hogan and Rodriguez, "Feedback control of the pusher-slider system: a story of hybrid and underactuated contact dynamics", WAFR 2016, https://arxiv.org/abs/1611.08268 — mode-aware feedback for planar pushing; our rotate stage uses measured angular progress similarly.
- Zhou and Mason, "Pushing revisited: differential flatness, trajectory planning and stabilization", IJRR 2019, https://doi.org/10.1177/0278364919872532.
- Nagabandi et al., "Deep dynamics models for learning dexterous manipulation", CoRL 2019, https://arxiv.org/abs/1909.11652 — ensemble dynamics models with MPC (the W32/W35 + MPC pattern).
- Phase 2.13/2.14 (this project): G0c continuation and state-statistic transfer (docs/cross_effector_wm_2_13, 2_14).

## 7. Reproduction

See HANDOFF_35.md for every queue command and the resume rule; analysis `python scripts/v35/analyze35.py`; world-model evaluation `OPLAY_DEVICE=cuda python scripts/v35/wmeval35.py`; outcome model `python scripts/v35/o35.py`; selection `python scripts/v35/select35.py fit --ctrl t35c && python scripts/v35/select35.py select`; page `python scripts/v35/site35.py`.
