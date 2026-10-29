"""Students (effector x environment), the rollout pool and the cost J = lg J_goal + lc J_contact + lr J_risk + lv J_ref.

Student fixtures are placed relative to the task's start footprint (a stop or wall beyond the far side, a second wall for a
corner, side rails along a ball's lane); task fixtures (stairs, slots, platform) are always present. Which of them a plan
uses, and for which role, is up to the planner. Rollouts run the bdex.gct executor (contact-anchored tracking of a planned
object path on the bounded end-effector-delta interface) in GCT-v0; every job carries its own path and start state, so the
same pool serves short transition-validation rollouts and full-program rollouts.
"""

from __future__ import annotations

import multiprocessing as mp

import numpy as np

from bdex.crt.modes import phases, signature, track_contacts, track_velocity
from bdex.crt.tasks import TASKS, evaluate, goal_error
from bdex.gct.motion import similarity, wxyz_to_R

STUDENTS = {
    "jaw_table": dict(effector="jaw", fixtures=[], label="jaw (push + grasp), open table"),
    "jaw_wall": dict(effector="jaw", fixtures=["wall_far"], label="jaw (push + grasp), wall beyond the far side"),
    "push_table": dict(effector="jaw_push", fixtures=[], label="closed-jaw pushes, open table"),
    "push_stop": dict(effector="jaw_push", fixtures=["stop_far"], label="closed-jaw pushes, 12 mm stop beyond the far side"),
    "push_stops": dict(effector="jaw_push", fixtures=["stop_far", "stop_far2"], label="closed-jaw pushes, two 12 mm stops (staged)"),
    "push_wall": dict(effector="jaw_push", fixtures=["wall_far"], label="closed-jaw pushes, wall beyond the far side"),
    "push_corner": dict(effector="jaw_push", fixtures=["wall_far", "wall_side"], label="closed-jaw pushes, corner (far + side wall)"),
    "push_rails": dict(effector="jaw_push", fixtures=["rails"], label="closed-jaw pushes, side rails"),
    "spatula_table": dict(effector="tool:spatula_wide", fixtures=[], label="mounted spatula, open table"),
    "spatula_stop": dict(effector="tool:spatula_wide", fixtures=["stop_far"], label="mounted spatula, 12 mm stop"),
    "hook_table": dict(effector="tool:hook_thin_long", fixtures=[], label="mounted hook, open table"),
    "rod_stop": dict(effector="tool:rod_thin", fixtures=["stop_far"], label="mounted rod, 12 mm stop"),
    "rod_rails": dict(effector="tool:rod_thin", fixtures=["rails"], label="mounted rod, side rails"),
}
TASK_STUDENTS = {
    "box_tip": ["push_table", "push_stop", "push_wall", "push_corner", "spatula_table", "spatula_stop", "hook_table", "rod_stop"],
    "box_flip": ["push_table", "push_stop", "push_stops", "push_corner", "spatula_table", "spatula_stop", "hook_table", "rod_stop"],
    "box_turn_air": ["push_table", "push_stop", "push_corner", "spatula_stop"],
    "ball_stairs": ["push_table", "push_rails", "spatula_table", "hook_table", "rod_rails", "jaw_table"],
    "tile_slot": ["jaw_table", "push_table", "push_stop", "spatula_table", "spatula_stop", "hook_table", "rod_stop"],
    "plate_flip": ["jaw_table", "push_table", "push_stop", "spatula_table", "hook_table"],
    "bar_insert": ["jaw_table", "push_table", "spatula_table", "hook_table"],
}
# toolbox students (bdex.crt.toolchange, scripts/crt/plan_toolchange.py): several effectors, one per action, the effector
# changed on a tool changer while the object rests between two actions; single-effector toolboxes are the controls
TOOLBOXES = {
    "spatula_jaw": dict(effectors=["jaw", "tool:spatula_wide"], fixtures=[], label="toolbox: bare jaw (push + grasp) + spatula, tool changes, open table"),
    "hook_jaw": dict(effectors=["jaw", "tool:hook_thin_long"], fixtures=[], label="toolbox: bare jaw (push + grasp) + hook, tool changes, open table"),
    "rod_jaw": dict(effectors=["jaw", "tool:rod_thin"], fixtures=[], label="toolbox: bare jaw (push + grasp) + rod, tool changes, open table"),
    "spatula_hook_jaw": dict(effectors=["jaw", "tool:spatula_wide", "tool:hook_thin_long"], fixtures=[],
                             label="toolbox: bare jaw + spatula + hook, tool changes, open table"),
    "all_jaw": dict(effectors=["jaw", "tool:spatula_wide", "tool:hook_thin_long", "tool:rod_thin"], fixtures=[],
                    label="toolbox: bare jaw + spatula, hook, rod, tool changes, open table"),
    "spatula_jaw_stop": dict(effectors=["jaw", "tool:spatula_wide"], fixtures=["stop_far"], label="toolbox: bare jaw + spatula, tool changes, 12 mm stop"),
    "jaw": dict(effectors=["jaw"], fixtures=[], label="toolbox control: bare jaw only (same planner), open table"),
    "spatula": dict(effectors=["tool:spatula_wide"], fixtures=[], label="toolbox control: spatula only (same planner), open table"),
}
STUDENTS.update({"toolbox_" + k: dict(effector="toolbox", **v) for k, v in TOOLBOXES.items()})
DARKF = [0.40, 0.42, 0.47, 1]


SFIX_NAMES = ("stop", "stop2", "wall", "wall_side", "rail_l", "rail_r")       # the student's own fixtures (W_sfix)


def student_fixtures(task, student, obj):
    """Task fixtures + the student's (marked "student": True: measured apart as W_sfix), relative to the start footprint
    (x = the far direction). Stops stand on the surface the object rests on (the table, or the plate_flip platform top: a
    stop at z = 0 there would be buried inside the platform)."""
    from bdex.crt.tasks import start_pose
    T = TASKS[task]; p, q = start_pose(task, obj)
    X = wxyz_to_R(q).apply(obj.hull_pts) + p; lo, hi = X.min(0), X.max(0); c = 0.5 * (lo + hi)
    zb = float(lo[2] - 0.0005) if lo[2] > 0.002 else 0.0          # support height under the start footprint
    out = [dict(f, student=False) for f in T["fixtures"]]
    for n in STUDENTS[student]["fixtures"]:
        if n == "stop_far" and task == "tile_slot":    # the tile turns over between the slots: a stop along the line between them
            out.append(dict(name="stop", center=[c[0], 0.0, 0.0025], half=[0.09, 0.004, 0.0025], color=DARKF))     # 5 mm (tile 24 mm)
        elif n == "stop_far":
            out.append(dict(name="stop", center=[hi[0] + 0.001 + 0.004, c[1], zb + 0.006], half=[0.004, 0.15, 0.006], color=DARKF))
        elif n == "stop_far2":                 # where the far edge lands after one tip over the first stop (+ the box height)
            x2 = hi[0] + 0.009 + (hi[2] - lo[2]) + 0.001
            out.append(dict(name="stop2", center=[x2 + 0.004, c[1], zb + 0.006], half=[0.004, 0.15, 0.006], color=DARKF))
        elif n == "wall_far":
            out.append(dict(name="wall", center=[hi[0] + 0.001 + 0.015, c[1], 0.08], half=[0.015, 0.22, 0.08], color=DARKF))
        elif n == "wall_side":
            out.append(dict(name="wall_side", center=[c[0] + 0.05, hi[1] + 0.001 + 0.015, 0.08], half=[0.20, 0.015, 0.08], color=DARKF))
        elif n == "rails":
            for s, nm in ((1, "rail_l"), (-1, "rail_r")):
                out.append(dict(name=nm, center=[0.05, c[1] + s * (0.5 * (hi[1] - lo[1]) + 0.025 + 0.01), 0.06], half=[0.42, 0.01, 0.06], color=DARKF))
    for f in out[len(T["fixtures"]):]:
        f["student"] = True
    return out


def tag_fixtures(fx):
    """Fixture specs with the student / task flag (older best.json / search.json specs have none: by name)."""
    return [dict(f, student=f.get("student", f["name"] in SFIX_NAMES)) for f in fx]


# ------------------------------------------------------------------------------------------------ roles from a robot trace

# GCTEnv.measure() detail recorded for the roles (run_episode extra_keys) and kept in the trace with the per-side points
ROLE_KEYS = ("W_robot_l", "W_robot_r", "W_robot_o", "n_robot", "n_robot_l", "n_robot_r", "n_robot_o", "n_table", "n_fixture",
             "W_sfix", "W_tfix", "c_sfix", "c_tfix", "W_fxs", "c_fxs", "n_fxs")


def _contact(cat, lab, W, c, n, vb=None, wb=None):
    F = np.asarray(W, float)[:3]; x = np.asarray(c, float)
    if np.linalg.norm(F) < 0.05 or not np.isfinite(x).all():
        return None
    n = np.asarray(n, float) if n is not None and np.isfinite(n).all() else F / np.linalg.norm(F)
    return dict(cat=cat, label=lab, body=lab, x=x, f=F, n=n, vb=np.zeros(3) if vb is None else vb(x), wb=np.zeros(3) if wb is None else wb)


def trace_contacts(tr, i, vt=None, wt=None):
    """Contact list (frame_contacts input) of step i of a GCT trace, per body as for the teacher: the table, each fixture
    (W_fxs; pooled "fixture" in older traces) and the robot per side (left / right finger, other links + tool; pooled "robot"
    in older traces), each with its force, force-weighted point and contact normal (n_*; F/|F| in older traces). The robot's
    body velocity at the point is the TCP's (vt, wt: track_velocity of tcp_p / tcp_q); the table and fixtures are at rest."""
    g = lambda k: tr[k][i] if k in tr else None
    vb = None if vt is None else (lambda x: vt[i] + np.cross(wt[i], x - tr["tcp_p"][i].astype(float)))
    wb = None if wt is None else wt[i]
    cts = [_contact("table", "table", tr["W_table"][i], tr["c_table"][i], g("n_table"))]
    if "W_fxs" in tr and tr["W_fxs"].ndim == 3:
        names = [str(s) for s in tr["fx_names"]] if "fx_names" in tr else [f"fx{j}" for j in range(tr["W_fxs"].shape[1])]
        cts += [_contact("fixture", names[j], tr["W_fxs"][i, j], tr["c_fxs"][i, j], tr["n_fxs"][i, j]) for j in range(len(names))]
    else:
        cts.append(_contact("fixture", "fixture", tr["W_fixture"][i], tr["c_fixture"][i], g("n_fixture")))
    if "W_robot_l" in tr:
        cts += [_contact("hand", "robot_" + s, tr["W_robot_" + s][i], tr["c_robot_" + s][i], g("n_robot_" + s), vb, wb) for s in ("l", "r", "o")]
    else:
        cts.append(_contact("hand", "robot", tr["W_robot"][i], tr["c_robot"][i], g("n_robot"), vb, wb))
    return [c for c in cts if c is not None]


def role_contacts(tr, obj):
    """Classified contacts of every step of a GCT trace (modes.track_contacts: the same estimator as for the teacher)."""
    t = tr["t"].astype(float)
    vt = wt = None
    if "tcp_p" in tr and "tcp_q" in tr:
        vt, wt = track_velocity(t, tr["tcp_p"].astype(float), tr["tcp_q"].astype(float))
    frames = [trace_contacts(tr, i, vt, wt) for i in range(len(t))]
    return track_contacts(t, tr["p"].astype(float), tr["q"].astype(float), frames, obj)


def role_signatures(tr, obj):
    return [signature(c) for c in role_contacts(tr, obj)]


def phase_signatures(t, sigs):
    """Sequence of coarse phase signatures (manipulation phases only: a group 'manip' present), consecutive duplicates merged."""
    out = []
    for ph in phases(t, sigs):
        s = tuple(tuple(x) for x in ph["sig"])
        if any(g == "manip" for g, _ in s) and (not out or out[-1] != s):
            out.append(s)
    return out


def seq_similarity(a, b):
    """1 - normalised edit distance between two phase-signature sequences; substitution cost = 1 - Jaccard."""
    if not a and not b:
        return 1.0
    n, m = len(a), len(b); D = np.zeros((n + 1, m + 1)); D[:, 0] = np.arange(n + 1); D[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            A, B = set(a[i - 1]), set(b[j - 1]); sub = 1 - (len(A & B) / len(A | B) if A | B else 1.0)
            D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + sub)
    return float(1 - D[n, m] / max(n, m))


# ------------------------------------------------------------------------------------------------ pool

_G = {}


def _init(cfg, barrier=None):
    import gymnasium as gym
    import bdex.gct.env  # noqa: F401
    from bdex.gct.effectors import Effector
    from bdex.gct.objects import load_object
    from bdex.gct.students import env_effector
    fx = tag_fixtures(cfg["fixtures"])
    # cfg["env_kw"] (opt-in): extra GCTEnv arguments, e.g. mu / mass_scale for perturbation tests (the controller keeps obj)
    env = gym.make("GCT-v0", obj=cfg["object"], fixtures=fx, effector=env_effector(cfg["effector"]), num_envs=1,
                   obs_mode="state", control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode=None,
                   render_backend="none", **cfg.get("env_kw", {}))     # the pool never renders: no Vulkan device (physics unchanged)
    _G.update(env=env, eff=Effector(cfg["effector"]), obj=load_object(cfg["object"]), fixtures=fx, barrier=barrier)


def _wait(_):
    _G["barrier"].wait(timeout=900)
    return 0


def _run(job):
    from bdex.gct.controller import run_episode
    from bdex.gct.students import episode_steps
    plan, ref, start, seed = job
    env = _G["env"]; u = env.unwrapped
    u.set_start(start[0], start[1], keep_z=True); env.reset(seed=int(seed))
    tr = run_episode(env, _G["eff"], _G["obj"], ref, plan, _G["fixtures"], max_steps=episode_steps(plan), extra_keys=ROLE_KEYS)
    keep = ("t", "p", "q", "W_table", "W_robot", "W_fixture", "c_robot", "c_table", "c_fixture", "tcp_p", "tcp_q", "seg", "c_robot_l", "c_robot_r", "c_robot_o") + ROLE_KEYS
    out = {k: np.asarray(tr[k], np.float32) for k in keep if k in tr}
    if "c_table" not in out:
        out["c_table"] = np.full((len(out["t"]), 3), np.nan, np.float32)
    out["fx_names"] = np.array([f["name"] for f in _G["fixtures"]])
    out.update(phase=tr["phase"], fail=tr["fail"], steps=tr["steps"])
    return out


class Pool:
    def __init__(self, cfg, workers=4, fresh=False):
        ctx = mp.get_context("spawn"); self.bar = ctx.Barrier(workers); self.workers = workers
        self.p = ctx.Pool(workers, initializer=_init, initargs=(cfg, self.bar), maxtasksperchild=1 if fresh else None)
        self.n = 0

    def warm(self):
        """Block until every worker has built its env (each takes one barrier job), so that the start-up is timed apart."""
        self.p.map(_wait, range(self.workers), chunksize=1)

    def run(self, jobs):
        self.n += len(jobs)
        return self.p.map(_run, jobs, chunksize=1)

    def close(self):
        self.p.terminate()


# ------------------------------------------------------------------------------------------------ cost

LAMBDA = dict(goal=1.0, contact=0.5, risk=1.0, ref=0.3)


def _frac(W):
    return float((np.linalg.norm(np.asarray(W)[:, :3], axis=1) > 0.3).mean())


def score(task, tr, obj, teacher=None, use=(), lam=LAMBDA):
    """J and the measured outcome of one rollout. use: subset of {"contact", "ref"} (teacher terms; goal and risk always).
    success: goal reached at rest, no explosion / fall and no sustained unsafe force; goal_success ignores the force flag.
    fix_frac: share of frames the student's own fixtures carry force (W_sfix; older traces: all fixtures), tfix_frac: the
    task's fixtures (W_tfix, None if not recorded)."""
    from bdex.gct.reference import _trim
    p = tr["p"][-1].astype(float); q = tr["q"][-1].astype(float)
    n = len(tr["p"]); k = max(0, n - 6); dt = max(1e-6, float(tr["t"][-1] - tr["t"][k])) if n > 1 else 1.0
    v = (tr["p"][-1] - tr["p"][k]).astype(float) / dt if n > 1 else np.zeros(3)
    w = (wxyz_to_R(q) * wxyz_to_R(tr["q"][k].astype(float)).inv()).as_rotvec() / dt if n > 1 else np.zeros(3)   # world frame
    ev = evaluate(task, p, q, v, w)
    fail = str(tr["fail"])
    risk = (5.0 if fail in ("explosion", "fell") else (2.0 if fail == "unsafe_force" else 0.0))
    risk += 0.02 * max(0.0, float(np.linalg.norm(tr["W_robot"][:, :3], axis=1).max()) - 60.0)
    goal_ok = bool(ev["success"]) and fail not in ("explosion", "fell"); ok = goal_ok and fail != "unsafe_force"
    J_goal = goal_error(task, p, q) + 3.0 * (not ok)
    out = dict(eval=ev, success=ok, goal_success=goal_ok, fail=fail, J_goal=J_goal, J_risk=risk,
               fix_frac=_frac(tr["W_sfix"] if "W_sfix" in tr else tr["W_fixture"]), tfix_frac=_frac(tr["W_tfix"]) if "W_tfix" in tr else None)
    J = lam["goal"] * J_goal + lam["risk"] * risk
    sigs = None
    if teacher is not None:
        sigs = role_signatures(tr, obj)
        ps = phase_signatures(tr["t"].astype(float), sigs)
        out["role_sim"] = seq_similarity(ps, teacher["phase_sigs"]); out["phases"] = [list(map(list, s)) for s in ps]
        qq = tr["q"].astype(float).copy()
        for i in range(1, len(qq)):
            if qq[i] @ qq[i - 1] < 0:
                qq[i] = -qq[i]
        tt, pp = tr["t"].astype(float), tr["p"].astype(float)
        sl = _trim(tt, pp, qq) if n >= 5 else slice(0, n)         # the moving part, cut like the teacher's T
        if sl.stop - sl.start < 2:
            sl = slice(0, n)
        m = sl.stop - sl.start
        S = dict(t=tt[sl] - tt[sl][0], pos=pp[sl], quat=qq[sl], modes=np.zeros((m, 3), int), W=np.zeros((m, 6)))
        sim = similarity(teacher["T"], S, n=80)
        out.update(ref_pos_cm=sim["pos_err_cm"], ref_rot_deg=sim["rot_err_deg"],          # path (DTW) error of the moving parts
                   ref_final_pos_cm=100 * float(np.linalg.norm(p - teacher["T"]["pos"][-1])),  # final-pose error, separate
                   ref_final_rot_deg=float(np.degrees((wxyz_to_R(q) * wxyz_to_R(teacher["T"]["quat"][-1]).inv()).magnitude())))
        if "contact" in use:
            J += lam["contact"] * 3.0 * (1 - out["role_sim"])
        if "ref" in use:
            J += lam["ref"] * (sim["pos_err_cm"] / 3 + sim["rot_err_deg"] / 20)
    out["J"] = float(J)
    return float(J), out
