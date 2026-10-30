"""Three-phase play curriculum inside each effector condition: contact acquisition (first 20 % of the budget), contact diversity
(next 35 %), pose / dynamics diversity (last 45 %). Phases also advance early on logged progress. Each phase sets the candidate-family
mixture and the intrinsic-score weights (initial values, logged, tuned only on training diagnostics).

Score = w_c * contact-bin novelty + w_p * object-POSE novelty (new orientation bins, resting states, flips; from the expected outcome
before a world model exists, from predicted poses afterwards) + w_d * cube-response bins + w_u * ensemble disagreement
+ w_T(t) * teacher - w_s * safety."""
from __future__ import annotations

PHASES = ("acquisition", "diversity", "dynamics")
PHASE_FRACTION = dict(acquisition=0.20, diversity=0.35, dynamics=0.45)

FAMILY_PROBS = dict(
    acquisition=dict(approach=0.36, press_drag=0.14, env_push=0.08, step_climb=0.08, sweep=0.07, radial=0.04, tangential=0.04, retract=0.04, snippet=0.05, random=0.10),
    diversity=dict(approach=0.20, press_drag=0.18, env_push=0.08, step_climb=0.10, tangential=0.09, radial=0.06, twist=0.08, sweep=0.06, retract=0.03, snippet=0.07, random=0.05),
    dynamics=dict(approach=0.12, press_drag=0.22, env_push=0.08, step_climb=0.12, tangential=0.11, radial=0.07, twist=0.09, sweep=0.06, retract=0.03, snippet=0.05, random=0.05),
)
WEIGHTS = dict(
    acquisition=dict(w_c=1.0, w_p=1.0, w_d=0.0, w_u=0.0, w_s=2.0),
    diversity=dict(w_c=0.8, w_p=1.5, w_d=0.5, w_u=0.3, w_s=2.0),
    dynamics=dict(w_c=0.4, w_p=2.0, w_d=0.8, w_u=0.3, w_s=2.0),
)
RANDOM_WALK_PROBS = dict(random=1.0)


def phase_for(tick: int, budget: int, archive_summary: dict | None = None) -> str:
    f = tick / max(1, budget)
    if f < PHASE_FRACTION["acquisition"]:
        if archive_summary and archive_summary.get("patches_touched_robot", 0) >= 12 and archive_summary.get("n_cov_bins", 0) >= 30:
            return "diversity"                                   # progress-triggered early transition
        return "acquisition"
    if f < PHASE_FRACTION["acquisition"] + PHASE_FRACTION["diversity"]:
        return "diversity"
    return "dynamics"
