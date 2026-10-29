"""Tool changes inside one plan: a toolbox student (the bare jaw and mounted tools, student.TOOLBOXES) drives each action
of a resting-state plan with one effector and changes the effector while the object rests between two actions.

Simulation. A *stage* is a maximal run of consecutive actions with the same effector. Every effector is its own robot model
(tools are fixed URDF links on the TCP: a tool-changer mount), so each stage runs in the GCT env of its effector. At the end
of a stage the tracker lifts the robot off (settle phase) and the robot holds still; the object must come to rest by itself
within T_SETTLE (|v| < V_REST and |w| < W_REST for REST_N consecutive control steps, no robot force), else the rollout ends
with fail = "not_at_rest". The next stage's env starts with the object at exactly that resting pose, zero velocity, and the
robot at its home pose. This state transfer of an object at rest is the one exception to "the object moves only by contact";
it is checked (rest test above) and measured (hand-over drift: object motion in the new env before the robot first touches
it). Not simulated: the arm's trip to the rack and the tool's put-down / pick-up (a passive tool changer, the mount the
fixed-link tools already assume); its duration T_CHANGE is added to the plan's duration.

Allocation. Every action of a candidate sequence is screened for every effector of the toolbox (wrench LP + geometry,
crt.planner.allocate), the best contacts per (action, effector) are run alone in physics (transition validation), and the
effector of each action is chosen over all assignments by cost = per-action validation cost + W_SWITCH per change; the best
few assignments become CEM candidates. Effectors are told apart only by these LP / physics results, never by name.
"""

from __future__ import annotations

import itertools
import multiprocessing as mp

import numpy as np

from bdex.crt import planner as PL
from bdex.crt.student import ROLE_KEYS, tag_fixtures

V_REST, W_REST, REST_N = 0.03, 0.1, 5      # object at rest for a tool change: m/s, rad/s, consecutive control steps (0.25 s)
F_FREE = 0.3                               # N: robot force below which the object is not touched
T_SETTLE = 2.0                             # s the object may take to come to rest after the robot lifted off
T_CHANGE = 8.0                             # s per tool change (rack trip, put down, pick up: not simulated, added to the duration)
W_SWITCH = 0.5                             # assignment cost of one change (an action that failed validation costs 1)
W_UNSAFE = 0.3                             # validated, but with a sustained force above the limit (a failure in held-out success)
DT = 0.05
KEEP = ("t", "p", "q", "W_table", "W_robot", "W_fixture", "c_robot", "c_table", "c_fixture", "tcp_p", "tcp_q", "seg", "c_robot_l",
        "c_robot_r", "c_robot_o", "tau", "jaw") + ROLE_KEYS
SEVERITY = {"": 0, "unsafe_force": 1, "not_at_rest": 2, "fell": 3, "explosion": 3}


def worst(a, b):
    return a if SEVERITY.get(a, 1) >= SEVERITY.get(b, 1) else b


# ------------------------------------------------------------------------------------------------ allocation

def _alloc_one(args):
    from bdex.gct.effectors import Effector
    obj, k, ref, segs, seq, fixtures, top = args
    cands, _ = PL.allocate(obj, Effector(k), ref, segs, seq, fixtures, top=top)
    return [[dict(c, eff=k) for c in cs] for cs in cands]


def allocate_all(obj, kinds, ref, segs, seq, fixtures, top=4, executor=None):
    """{effector kind: candidate contacts per action} (crt.planner.allocate per effector); every contact carries its "eff".
    executor: a process pool that screens the effectors in parallel (the screen is single-threaded numpy / LP)."""
    jobs = [(obj, k, ref, segs, seq, fixtures, top) for k in kinds]
    return dict(zip(kinds, executor.map(_alloc_one, jobs) if executor is not None else map(_alloc_one, jobs)))


def result_cost(r):
    """Cost of one validation rollout r = (validated, end_pos_err_m, end_up_err_deg[, sustained unsafe force]): 0..0.1 from
    the end error, + W_UNSAFE if the force stayed above the limit (validated anyway, as in plan.py), + 1 if not validated."""
    return 0.05 * min(2.0, r[1] / 0.04 + r[2] / 20) + W_UNSAFE * bool(len(r) > 3 and r[3]) + (0.0 if r[0] else 1.0)


def action_cost(results):
    """Cost of one (action, effector): its best validation rollout (result_cost); no contact = inf."""
    return min(map(result_cost, results)) if results else np.inf


def assignments(C, keep=2, w_switch=W_SWITCH, min_changes=0):
    """Best `keep` effector assignments for one sequence. C: (n_actions, n_effectors) per-action costs (inf: infeasible).
    Total = sum of the action costs + w_switch per change of effector between consecutive actions (the first effector is
    free: the robot starts with any tool mounted). min_changes: only assignments with at least that many changes (an
    ablation that forces a tool change). Returns [(total, tuple of effector indices)], finite totals only."""
    n, m = C.shape
    out = []
    for a in itertools.product(range(m), repeat=n):
        nc = sum(a[j] != a[j - 1] for j in range(1, n))
        c = float(sum(C[j, e] for j, e in enumerate(a))) + w_switch * nc
        if np.isfinite(c) and nc >= min_changes:
            out.append((c, a))
    out.sort(key=lambda x: (x[0], sum(a != b for a, b in zip(x[1][1:], x[1][:-1]))))
    return out[:keep]


def split_stages(plan, kinds):
    """[(kind, stage plan, [action indices])]: maximal runs of consecutive actions with one effector (kinds: per action)."""
    out = []
    for j, (seg, k) in enumerate(zip(plan["segments"], kinds)):
        if out and out[-1][0] == k:
            out[-1][1]["segments"].append(seg); out[-1][2].append(j)
        else:
            out.append((k, dict(plan, segments=[seg]), [j]))
    return out


def describe(seq, kinds, label=None):
    """Sequence description with the effector of each action ([tool:spatula_wide], [jaw]); reports only."""
    label = label or (lambda k: k)
    return " -> ".join("%s {%s}" % (PL.describe([a]), label(k)) for a, k in zip(seq, kinds))


# ------------------------------------------------------------------------------------------------ multi-stage rollout

def _hold(env, jaw, keys, record=None):
    """The robot holds still (the tracker's settle phase lifted it off); step until the object rests REST_N steps in a row
    without robot force, at most T_SETTLE. Returns (at rest, hold trace, last measurement)."""
    import torch
    u = env.unwrapped; a = torch.zeros(1, 7); a[0, 6] = float(jaw)
    tr = {k: [] for k in keys}; n_ok = 0; m = u.measure()
    for _ in range(int(round(T_SETTLE / DT))):
        env.step(a); m = u.measure()
        for k in keys:
            tr[k].append(m[k])
        if record is not None:
            record(u, m, None)
        still = np.linalg.norm(m["v"]) < V_REST and np.linalg.norm(m["w"]) < W_REST and np.linalg.norm(m["W_robot"][:3]) < F_FREE
        n_ok = n_ok + 1 if still else 0
        if n_ok >= REST_N:
            return True, tr, m
    return False, tr, m


def run_stages(get_env, stages, ref, start, seed, obj, fixtures, record=None, extra_keys=ROLE_KEYS, on_change=None):
    """Execute a multi-effector program. stages: [(effector kind, plan, action indices)] (split_stages); get_env(kind) ->
    (env, Effector). Returns one trace (KEEP keys concatenated over stages and hand-over holds; t includes T_CHANGE per
    change; seg = global action index; stage = stage index) with fail (most severe over stages), changes (per change: time,
    rest state, hold time, hand-over drift) and n_changes. record(u, m, tracker) as in run_episode; on_change(i, info) is
    called between stages (renderers insert a card)."""
    from bdex.gct.controller import run_episode
    from bdex.gct.students import episode_steps
    keys = None; parts = []; changes = []; fail = ""; t_next = 0.0
    p, q = np.asarray(start[0], float), np.asarray(start[1], float)
    for si, (kind, plan, acts) in enumerate(stages):
        env, eff = get_env(kind); u = env.unwrapped
        u.set_start(p, q, keep_z=True); env.reset(seed=int(seed) + 7919 * si)
        p_in = u.measure()["p"].copy(); q_in = u.measure()["q"].copy()
        tr = run_episode(env, eff, obj, ref, plan, fixtures, max_steps=episode_steps(plan), extra_keys=extra_keys, record=record)
        keys = keys or [k for k in tr if k not in ("phase", "fail", "steps", "slides", "t")]
        n = len(tr["p"]); seg_g = np.asarray(acts)[np.clip(np.asarray(tr["seg"], int), 0, len(acts) - 1)]
        part = {k: np.asarray(tr[k]) for k in keys}; part.update(seg=seg_g, stage=np.full(n, si), phase=np.asarray(tr["phase"]),
                                                               t=t_next + DT * np.arange(n))
        if si:                                     # hand-over drift: object motion before the robot first touches it
            touch = np.nonzero(np.linalg.norm(part["W_robot"][:, :3], axis=1) > F_FREE)[0]; i1 = int(touch[0]) if len(touch) else n
            from bdex.gct.motion import wxyz_to_R
            dp = np.linalg.norm(part["p"][:max(i1, 1)] - p_in, axis=1).max()
            dr = np.degrees((wxyz_to_R(part["q"][:max(i1, 1)]) * wxyz_to_R(q_in).inv()).magnitude()).max()
            changes[-1].update(drift_mm=1000 * float(dp), drift_deg=float(dr), steps_untouched=i1,
                               set_err_mm=1000 * float(np.linalg.norm(p_in - p)))
        parts.append(part); fail = worst(fail, tr["fail"]); t_next = float(part["t"][-1]) + DT
        if tr["fail"] in ("explosion", "fell") or si == len(stages) - 1:
            break
        ok, hold, m = _hold(env, float(tr["jaw"][-1]), [k for k in keys if k not in ("tau", "seg", "jaw")] + ["v", "w"], record)
        nh = len(hold["p"])
        hp = {k: np.asarray(hold[k]) for k in hold if k not in ("v", "w")}
        hp.update(tau=np.full(nh, part["tau"][-1]), seg=np.full(nh, seg_g[-1]), jaw=np.full(nh, part["jaw"][-1]), stage=np.full(nh, si),
                  phase=np.array(["change"] * nh), t=t_next + DT * np.arange(nh))
        parts.append(hp); t_next = float(hp["t"][-1]) + DT
        info = dict(after_action=int(acts[-1]), from_eff=kind, to_eff=stages[si + 1][0], t=t_next, at_rest=bool(ok), hold_s=DT * nh,
                    v=float(np.linalg.norm(m["v"])), w=float(np.linalg.norm(m["w"])), p=m["p"].tolist(), q=m["q"].tolist())
        changes.append(info)
        if on_change is not None:
            on_change(si, info)
        if not ok:
            fail = worst(fail, "not_at_rest"); break
        p, q = m["p"].copy(), m["q"].copy(); t_next += T_CHANGE
    out = {k: np.concatenate([pt[k] for pt in parts]) for k in parts[0] if all(k in pt for pt in parts)}
    out.update(fail=fail, changes=changes, n_changes=len(changes), steps=len(out["p"]), duration_s=float(out["t"][-1]))
    return out


# ------------------------------------------------------------------------------------------------ pool

_G = {}


def _init(cfg):
    from bdex.gct.objects import load_object
    _G.update(cfg=cfg, envs={}, effs={}, obj=load_object(cfg["object"]), fixtures=tag_fixtures(cfg["fixtures"]))


def _get_env(kind):
    """One GCT env per robot model (the bare jaw serves jaw and jaw_push), created on first use in this worker; at most
    cfg["max_envs"] (default 2) are kept, the least recently used one is closed (memory: ~0.2-0.3 GB per env)."""
    from bdex.gct.effectors import Effector
    from bdex.gct.students import env_effector
    uid = env_effector(kind)
    if uid in _G["envs"]:
        _G["envs"][uid] = _G["envs"].pop(uid)                     # most recently used last
    else:
        import gymnasium as gym
        import bdex.gct.env  # noqa: F401
        while len(_G["envs"]) >= _G["cfg"].get("max_envs", 2):
            _G["envs"].pop(next(iter(_G["envs"]))).close()
        _G["envs"][uid] = gym.make("GCT-v0", obj=_G["cfg"]["object"], fixtures=_G["fixtures"], effector=uid, num_envs=1, obs_mode="state",
                                   control_mode="pd_ee_delta_pose", sim_backend="physx_cpu", render_mode=None, render_backend="none")
    if kind not in _G["effs"]:
        _G["effs"][kind] = Effector(kind)
    return _G["envs"][uid], _G["effs"][kind]


def _run(job):
    stages, ref, start, seed = job
    tr = run_stages(_get_env, stages, ref, start, seed, _G["obj"], _G["fixtures"])
    out = {k: (np.asarray(v, np.float32) if k in KEEP and np.asarray(v).dtype.kind == "f" else v) for k, v in tr.items()}
    if "c_table" not in out:
        out["c_table"] = np.full((len(out["t"]), 3), np.nan, np.float32)
    out["fx_names"] = np.array([f["name"] for f in _G["fixtures"]])
    return out


class Pool:
    """Rollout pool for multi-stage jobs (stages, ref, start, seed); each worker keeps one env per robot model."""

    def __init__(self, cfg, workers=2):
        self.p = mp.get_context("spawn").Pool(workers, initializer=_init, initargs=(cfg,))
        self.n = 0

    def run(self, jobs):
        self.n += len(jobs)
        return self.p.map(_run, jobs, chunksize=1)

    def close(self):
        self.p.terminate()
