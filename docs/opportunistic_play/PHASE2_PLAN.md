# Phase 2 plan — cross-effector world model with contact-centric conditioning and knowledge-guided play
(user request 2026-10-29 23:10; starts after Phase 1 wraps up ≈ 03:00; new artifact page, 30-min updates, memory caps as in CLAUDE.md)

## Research question
Can a world model learn transferable contact dynamics across geometrically different effectors and generalize to unseen tools (and,
next phase, unseen fixtures)? Primary claim: **improved data-collection efficiency for a new effector at matched world-model
initialization**; OOD generalization and MPC success are downstream evidence. Prediction accuracy alone is not the criterion.

## Effector library (YCB, held in the jaw; fixed mounts, no tool switching)
- Automatic mount from the hull: grasp axis = smallest horizontal extent ≤ 80 mm, protrusion axis = longest extent, grip 25–35 mm from the
  near end; collision = convex hull (or VHACD parts where the hull is much larger than the mesh); logged mass from YCB.
- Physical-usability screen (not a performance screen, to avoid selection bias): fits the 85 mm jaw, hull volume > 20 cm³, can reach the
  object on the table without body–table interference at the pre-contact poses, protrusion ≤ 20 cm.
- Geometry families: boxes (sugar, cracker, pudding, gelatin, wood block, foam brick, dice), cans/cylinders (soup, tuna, potted meat, marker,
  bleach, mustard), round (apple, lemon, peach, orange, pear, plum, balls), elongated tools (spatula, fork, spoon, knife, screwdrivers,
  hammer, wrench), irregular (banana, strawberry, mug, drill, scissors, clamps, cups).
- Split (geometry-stratified, fixed before any run): 15 training effectors covering all families; 5 OOD effectors = unseen instances of
  familiar families (e.g. gelatin box, racquetball) + unseen families (e.g. mug, scissors, banana). OOD effectors never contribute to
  exploration, training or model selection. Report both OOD groups separately.
- Fixture: the step is fixed (position/height) in this phase to assist tumbling/flipping; fixture conditioning is only tested next phase.

## Conditioning (contact-centric, not effector-centric)
`s_{t+1} = F(s_t, a_t, z_e, z_c, z_f)`: z_e = global effector descriptor (PointNet over surface points + normals + curvature, TCP frame);
z_c = **local contact geometry**: the K nearest effector surface points to the object in the object frame with their normals, curvature and
signed distance, plus the nearest object patch; z_f = fixture geometry (held fixed here). Ablations: global-only, local-only, both,
one-hot ID; metrics: contact-transition prediction accuracy, held-out rollout error on ID and OOD effectors, zero-shot OOD MPC success,
new-effector adaptation sample efficiency.

## Knowledge-guided play (continual: explore → update archive → train WM → guide next)
Shared object-centric archive b = (c_o, c_e, m_t, m_{t+1}, ΔT_o, G): object patch/normal, local effector contact geometry, modes before/after,
object motion, fixture configuration. For a new effector: A. transferable coverage (archive transitions geometrically feasible but unverified
for this effector), B. uncertainty-guided (shared ensemble disagreement on feasible actions), C. reserved novelty budget (configurations not in
the archive). Score `λ_T R_transfer + λ_N R_novelty + λ_U R_uncertainty + λ_D R_dynamics − λ_S C_safety`; matched candidate generator and CEM
screening; incremental WM updates with balanced replay across effectors and modes; adaptive per-effector budgets from learning progress.
Arms at matched new-interaction budgets and the same pretrained WM: independent / WM-guided / archive-guided / full.

## Evaluation
1. Exploration efficiency: interactions to reach matched contact-transition coverage, pose coverage, flips. 2. WM learning efficiency vs
cumulative data (old and new effectors). 3. MPC success (cube reorientation with the fixed step). 4. Zero-shot OOD prediction and MPC.
5. Continual learning: no degradation on earlier effectors. Control: knowledge-guided vs independent play from the SAME pretrained WM.

## Milestones
M1 shared archive across effectors (object-centric comparability) · M2 geometry-aware retrieval of transferable patterns (feasible for the
new effector) · M3 uncertainty-guided candidate selection beats independent play on informative-contact coverage · M4 continual WM updates
with balanced replay (no severe forgetting) · M5 adaptive curriculum / budgets (fewer interactions to matched prediction or MPC) · M6
sequential multi-effector evaluation + OOD tests. Reuse: MLP ensemble, contact extraction, candidate generator, CEM; new: archive retrieval,
transfer-aware scoring, incremental training, adaptive acquisition.

## Compute plan (31 GB RAM, CPU torch)
Per effector 4 000 play ticks (≈ 10 min) in the continual sequence (full arm); ablation arms on 4 effectors at sequence positions 3/7/11/15;
WM updates incremental (checkpoint/resume); evaluations 15 trials × 120 actions, ≤ 4 planner jobs in parallel; OOD zero-shot on 5 effectors,
adaptation curves (1 000 / 2 500 ticks) on 2 of them. Results `results/oplay2/`, page `artifacts/cross-effector-wm/`.
