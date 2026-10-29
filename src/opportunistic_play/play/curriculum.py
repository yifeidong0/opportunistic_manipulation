"""Three-phase play curriculum inside each effector condition: contact acquisition (first 20 % of the budget), contact diversity
(next 35 %), dynamics diversity (last 45 %). Phases also advance early on logged progress. Each phase sets the candidate-family
mixture and the intrinsic-score weights (initial values, logged, tuned only on training diagnostics)."""
from __future__ import annotations

PHASES = ("acquisition", "diversity", "dynamics")
PHASE_FRACTION = dict(acquisition=0.20, diversity=0.35, dynamics=0.45)

FAMILY_PROBS = dict(
    acquisition=dict(approach=0.55, sweep=0.15, radial=0.05, tangential=0.05, retract=0.05, snippet=0.05, random=0.10),
    diversity=dict(approach=0.30, tangential=0.15, radial=0.10, twist=0.10, sweep=0.10, retract=0.05, snippet=0.10, random=0.10),
    dynamics=dict(approach=0.15, tangential=0.20, radial=0.15, twist=0.15, sweep=0.10, retract=0.05, snippet=0.10, random=0.10),
)
WEIGHTS = dict(
    acquisition=dict(w_c=1.0, w_d=0.0, w_u=0.0, w_s=2.0),
    diversity=dict(w_c=1.0, w_d=0.6, w_u=0.3, w_s=2.0),
    dynamics=dict(w_c=0.5, w_d=1.0, w_u=0.3, w_s=2.0),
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
