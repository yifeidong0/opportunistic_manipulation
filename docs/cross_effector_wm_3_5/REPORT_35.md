# Phase 3.5 report — contact-mode control, graph-guided learning and tool/grasp selection under a rigid tool attachment

Status: **IN PROGRESS** (draft structure; numbers are filled from RESULTS_35.md as runs complete). Updated 2026-11-10 13:50 CET. Branch `nov_5_contact_graph_2_13`.

## 1. Question

Does fixing the tool-to-gripper transform (no grasp acquisition, no in-hand slip) and adding (a) a contact-closed tipping skill with measured mode verification, (b) graph-guided play collection with failure-boundary practice, (c) a world model and a skill-outcome model trained on that play, and (d) learned tool/grasp selection over a 47-tool catalog, improve manipulation success over the Phase 3.3 controller on the broad historical core (1,039 trials, 20 tools, 36 objects, 0 or 1 fixture)? Two pre-declared hypotheses (PLAN_35.md): H1 final controller > legacy baseline on the core; H2 learned TG selection > universal fixed configuration on the selection suite.

## 2. Method

See METHOD_35.md for the full specification. In short: a rigid attachment at reset (SAPIEN drive lock, tool–gripper collisions off, rotational-inertia floor 1e-3 kg m²; v2 after a measured angular-drift problem in v1), the Phase 3.3 planner a1 with W32 as the legacy baseline (`a1f`), the tipping skill `tip35` (navigate → seek contact → drive to a blocker → verify pivot → rotate with measured angular progress and force regulation → release → settle), the play collector `play35` with arms U / G (G0c continuation) / GB (G0c + teacher and on-policy branches), the world models W35 (GeomWM31 architecture, from scratch on the rigid-tool play; matched U/G/GB variants), the skill-outcome model O35, and the selectors (universal fixed, bin-fixed, random, geometry, learned T/G/TG from V35).

## 3. Results

(filled from RESULTS_35.md)

## 4. Failures and limits

(filled from RESULTS_35.md and RUN_LOG_35.md)

## 5. Next

## 6. Related work

- Chavan-Dafle et al., "Extrinsic dexterity: in-hand manipulation with external forces", ICRA 2014, doi 10.1109/ICRA.2014.6907062 — pivoting against the environment; here the environment is a blocker for the object, the tool is rigid.
- Hogan and Rodriguez, "Feedback control of the pusher-slider system: a story of hybrid and underactuated contact dynamics", WAFR 2016, https://arxiv.org/abs/1611.08268 — mode-aware feedback for planar pushing; our rotate stage uses measured angular progress similarly.
- Zhou and Mason, "Pushing revisited: differential flatness, trajectory planning and stabilization", IJRR 2019, https://doi.org/10.1177/0278364919872532.
- Nagabandi et al., "Deep dynamics models for learning dexterous manipulation", CoRL 2019, https://arxiv.org/abs/1909.11652 — ensemble dynamics models with MPC (the W32/W35 + MPC pattern).
- Phase 2.13/2.14 (this project): G0c continuation and state-statistic transfer (docs/cross_effector_wm_2_13, 2_14).

## 7. Reproduction

See HANDOFF_35.md for every queue command and the resume rule; analysis `python scripts/v35/analyze35.py`; page `python scripts/v35/site35.py`.
