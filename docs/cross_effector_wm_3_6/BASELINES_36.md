# Phase 3.6 — Literature-adapted baselines (sources, fidelity, limitations)

Updated: 2026-11-11 13:02 CET. Both adapters are **proposed adaptations to this benchmark, not reproductions of the published systems.** All arms share the same measured state (evaluation bypasses perception), the same robot (xArm7 + rigidly mounted tool), the same success criterion (30° / 3 cm, 3 settled ticks), the same 600-tick budget, the same safety stop and reflex, and the same orientation-first goal staging.

## B1 — PDDM optimizer adaptation (`pddm36`, src/opportunistic_play/planning/pddm36.py)
- Paper: Nagabandi, Konolige, Levine, Kumar, *Deep Dynamics Models for Learning Dexterous Manipulation*, CoRL 2019 / PMLR v100 (https://proceedings.mlr.press/v100/nagabandi20a.html). Author code: https://github.com/google-research/pddm (not executed here; the optimizer was re-implemented from Algorithm 1 / §3.2 of the paper).
- Kept: temporally filtered action sampling n_t = β·u_t + (1−β)·n_{t−1} around a mean sequence μ (β = 0.6, σ = 0.4); reward-weighted refinement μ ← Σ_k exp(γ(R_k − R_max)) a_k / Σ (γ = 10); ensemble dynamics model rollouts; replanning at every decision with warm start (μ shifted, tail repeated).
- Adapted: embodiment (7-D bounded delta end-effector pose per 0.1 s tick, jaw constant; the paper used a 24-DoF hand); observations (our privileged object/tool state); dynamics model = our frozen W32 ensemble (5 members) through the same `rollout_core` call as OURS — PDDM trains no model of its own here; cost = exactly OURS' world-model cost (masked geodesic + 1000 deg/m × planar error, hold penalty, z risk, CVaR_0.4 over members, 0.15 × disagreement) plus one workspace penalty on the predicted TCP (`ws_pen`, replaces the IK / workspace filters PDDM has no counterpart for).
- Budget: N = 24 sequences × H = 40 ticks × 5 members = 4,800 model transitions per decision = OURS (24 candidates × 40 × 5); 1 refinement iteration; 2 executed ticks per decision. Wall time 0.49 s per decision (OURS ≈ 0.05–0.3 s) because OURS evaluates its primitives in a batch while PDDM re-rolls every decision.
- Validation: reachable reposition case, planar error 13.0 → 5.8 cm in 150 ticks (min 3.1 cm); no geometric primitives, no navigation phase (acts from the current TCP pose). A hybrid seeded by our primitives is NOT implemented.
- Coverage: see RESULTS_36.md (a balanced CORE36 prefix; PDDM at 0.5 s/decision costs ≈ 4 min per 600-tick trial, so the full 1,029-trial core is out of the 12-hour budget).

## B2 — kPAM 2.0-inspired contact-frame feedback (`kpam36`, src/opportunistic_play/planning/kpam36.py)
- Paper: Gao, Tedrake, *kPAM 2.0: Feedback Control for Category-Level Robotic Manipulation*, RA-L 2021 (https://arxiv.org/abs/2102.06279); project https://sites.google.com/view/kpam2/.
- Kept: oriented keypoints on the object, an object-centric motion command computed from the keypoint error, local feedback that re-selects the command from the measured state (every 10 push ticks), no learned lookahead.
- Adapted: keypoints are **geometry-derived and privileged** (hull COM, support points, 600 hull-surface samples with normals from the measured pose; no perception); the task is non-prehensile pushing / pivoting with a mounted tool instead of insertion / wiping: translation = push through the COM from the far side below the tipping height, yaw = tangential push with the largest torque arm, face change = push at 0.8 H on the face opposite the fall direction; grasp-transform compensation places the tool working point (tip) on the contact point via the measured T_GT; approach feasibility shares OURS' IK walk (`MPC28._kin_ok`); force limit 30 N with 1 cm back-off; stall / 120-tick re-selection.
- Applicability flag `stats.applicable`: 1 for translation, yaw and single-axis tipping; 0 for compound rotations (tilt > 25° and residual yaw > 45°) — such tasks are reported separately as "not implemented by the baseline", not as measured failures of the published method.
- Validation (200 ticks): reposition 13.0 → 1.3 cm (success at tick 183); yaw 90 → 36°; face-change push made contact (48 N peak) without tipping. Through eval36: a fresh face-change trial succeeded at tick 48, a low-wall trial timed out.

## B3 — Energy-informed robustness guidance (not run)
- Dong, Zhang, Calinon, Pokorny, *Robustness-Aware Tool Selection and Manipulation Planning with Learned Energy-Informed Guidance* (author-hosted PDF; venue/year to be verified before citing). The minimum-escape-energy estimator and its labelled training pipeline are not available in this repository; a perturbation-success or lever-arm heuristic would not be the published quantity. Documented as related work only.

## Comparison integrity notes
- Same W32 checkpoint for OURS-with-W32, a2rk_ref and PDDM (hash a900ce6969fff758 recorded in every record); kPAM uses no model.
- Equal model-transition budget per decision (PDDM = OURS); wall time per decision differs and is reported.
- Neither adapter was tuned on CORE36; development used the Phase 3.5 smoke scenes and SMOKE36 only.
