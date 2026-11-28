"""Phase 3.11 development ablation of the route pool (ITERATION_311.md, 'A1 -- route pool without direction-diverse pivots', registered
2026-11-18 14:00). Planner311's first-level pool and second-level proposals are wrapped so that candidates whose tag is listed in the
planner config's 'drop_tags' are removed before L2 scoring; the removed counts are written into the planner's per-call pool_stats
(saved in every trial record): 'drop1_<tag>' at the first level, 'drop2' summed over the second-level calls of that route decision.
Inactive (identical behaviour) unless a controller's planner sets drop_tags. Installed only by scripts/v311/eval311h.py on development
panels; plan311.py itself is unchanged."""
from __future__ import annotations

ABL311_VERSION = "abl311-v1"


def _drop(c):
    return set((c or {}).get("drop_tags") or [])


def install():
    from opportunistic_play.phase311.plan311 import Planner311
    if getattr(Planner311, "_abl311", False):
        return
    _new, _second = Planner311._new_props, Planner311._second_props

    def _new_props(self, m):
        out, st = _new(self, m); d = _drop(self.c)
        if not d:
            return out, st
        keep = [x for x in out if x[0].get("tag") not in d]
        for t in d:
            st["drop1_" + t] = sum(x[0].get("tag") == t for x in out); st[t] = 0
        st["abl"] = ABL311_VERSION; st["drop2"] = 0
        return keep, st

    def _second_props(self, m2):
        c2 = _second(self, m2); d = _drop(self.c)
        if not d:
            return c2
        keep = [x for x in c2 if x[0].get("tag") not in d]
        if self.pool_stats:
            self.pool_stats[-1]["drop2"] = self.pool_stats[-1].get("drop2", 0) + len(c2) - len(keep)
        return keep

    Planner311._new_props, Planner311._second_props, Planner311._abl311 = _new_props, _second_props, True
