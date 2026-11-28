"""Phase 3.11 crash fix for development runs only (found 2026-11-18 10:30 in FINAL311 logs; RESULTS_311 §7, ITERATION_311 'Evaluator crash').
plan311.imagine311 gives a primitive without contact fields the placeholders fp_tcp = 0 and a_w = +z, but tests only for fp_tcp. An edge
flip (EdgeFlip310 and subclasses) whose lift is already prepared has fp_tcp (set with its lift approach a_lift) but no a_w, so
imagine38.measure_from_state raises AttributeError as soon as the world model predicts tool-object contact, and the evaluator process dies
(FINAL311: 10 flat311 and 3 ours311 trials; the rest of each 3-trial chunk was never started).
Fix: EdgeFlip310.a_w becomes a settable property: a value assigned by imagine311 is returned unchanged (identical to before on every path
that did not crash); otherwise the flip's own lift approach a_lift, or the same +z placeholder when no lift is prepared. Behaviour changes
only where the frozen code crashed. Installed by scripts/v311/eval311g.py; the frozen evaluator (eval311.py) is unchanged."""
import numpy as np

FIX311_VERSION = "fix311-v1"


def install():
    from opportunistic_play.phase310.edge310 import EdgeFlip310
    if getattr(EdgeFlip310, "_fix311", False):
        return

    def _get(self):
        v = self.__dict__.get("_a_w_fix311")
        if v is not None:
            return v
        a = self.__dict__.get("a_lift")
        return np.asarray(a, float) if a is not None else np.array([0.0, 0.0, 1.0])

    def _set(self, v):
        self.__dict__["_a_w_fix311"] = np.asarray(v, float)

    EdgeFlip310.a_w = property(_get, _set); EdgeFlip310._fix311 = True
