"""Phase 3.10 post-hoc arm with a two-tip subgoal (RESULTS §16): scripts/v310/eval310.py's control loop with one added stage, applied as exact,
asserted source replacements at import (eval310.py itself is unchanged and stays the reference). For a goal that needs two tips (start error
>= tip.start_deg, i.e. the object roughly upside down relative to the goal), the MPC and the route step first pursue an intermediate
orientation 90 deg along the start-to-goal rotation (R_mid = Rot(axis, 90 deg) R_now, axis of R_goal R_now^-1); the stage ends when the object
is within tip.enter_deg of R_mid or within tip.exit_final_deg of the final goal, and re-enters (at most tip.max_switches times) if the final error
climbs back above tip.start_deg + 15. Success is always judged against the final goal (Gate(goal) unchanged). Geometry only: no object names.
Also registers FRESHFACE310 (as eval310f.py).
  python scripts/v310/eval310t.py --ctrl anchor310_tip --seed 0 --out results/phase_3_10/eval/dev/anchor310_tip --ids ..."""
import json, sys, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPL = [
    # 1. subgoal state after the repose staging set-up
    ('''        if goal_A is not None:
            st_phase = "A"; pl36.set_goal(goal_A); pl38.set_goal(goal_A); log["dec"].append([0, 0, "stage:A", 0.0])
''', '''        if goal_A is not None:
            st_phase = "A"; pl36.set_goal(goal_A); pl38.set_goal(goal_A); log["dec"].append([0, 0, "stage:A", 0.0])
        tip = spec.get("tip"); tip_phase = False; tip_switches = 0; goal_T = None
        def _mid_goal(Rc_):
            rv = (R_goal * Rc_.inv()).as_rotvec(); th = float(np.linalg.norm(rv)); ax = rv / max(th, 1e-9)
            return GoalSpec(p=None, R=R.from_rotvec(ax * np.radians(90.0)) * Rc_, **tol)
        if tip and R_goal is not None and eR0 >= float(tip.get("start_deg", 135.0)):
            goal_T = _mid_goal(Rs); tip_phase = True; R_plan = goal_T.R; pl36.set_goal(goal_T); pl38.set_goal(goal_T); log["dec"].append([0, 0, "tip:T", round(eR0, 1)])
'''),
    # 2. stage switching at the top of every decision; repose staging is suspended while the subgoal is active
    ('''        while n_act < max_actions and reason is None and gate.t1 is None:
            if st_phase is not None:
''', '''        while n_act < max_actions and reason is None and gate.t1 is None:
            if tip_phase:
                Rc_ = wxyz_to_R(m["q"]); e_mid = float(geodesic_deg(Rc_, goal_T.R)); eR_f, _ = goal.errors(com(m), Rc_)
                if e_mid <= float(tip.get("enter_deg", 30.0)) or eR_f <= float(tip.get("exit_final_deg", 110.0)):
                    tip_phase = False; tip_switches += 1; R_plan = R_goal; g_ = goal_A if st_phase == "A" else goal; pl36.set_goal(g_); pl38.set_goal(g_); pl36.intent = None; log["dec"].append([n_act, 0, "tip:off", round(e_mid, 1)])
            elif tip and goal_T is not None and tip_switches < int(tip.get("max_switches", 4)):
                Rc_ = wxyz_to_R(m["q"]); eR_f, _ = goal.errors(com(m), Rc_)
                if eR_f >= float(tip.get("start_deg", 135.0)) + 15.0:
                    goal_T = _mid_goal(Rc_); tip_phase = True; tip_switches += 1; R_plan = goal_T.R; pl36.set_goal(goal_T); pl38.set_goal(goal_T); pl36.intent = None; log["dec"].append([n_act, 0, "tip:T", round(eR_f, 1)])
            if st_phase is not None and not tip_phase:
'''),
    # 3. record the subgoal switches
    ('stage_final=st_phase, stage_switches=st_switches,', 'stage_final=st_phase, stage_switches=st_switches, tip_switches=tip_switches, tip_final=tip_phase,'),
    ('print(f"[eval310 {spec[\'name\']}]', 'print(f"[eval310t {spec[\'name\']}]'),
]
src = (ROOT / "scripts/v310/eval310.py").read_text()
for a, b in REPL:
    assert src.count(a) == 1, f"eval310t: replacement anchor not found exactly once: {a[:70]!r}"
    src = src.replace(a, b)
E = types.ModuleType("eval310t"); E.__file__ = str(ROOT / "scripts/v310/eval310.py"); sys.modules["eval310t"] = E
exec(compile(src, str(ROOT / "scripts/v310/eval310.py") + " [+ eval310t tip stage]", "exec"), E.__dict__)
_f = E.D / "MANIFEST_310_freshface.json"
if _f.exists():
    _m = json.loads(_f.read_text())
    for t in _m["trials"]:
        E.E38.TRIALS[t["id"]] = t
    E.MSHA["MANIFEST_310_freshface.json"] = _m.get("sha256")

if __name__ == "__main__":
    E.main()
