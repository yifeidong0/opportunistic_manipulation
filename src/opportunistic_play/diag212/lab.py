"""Phase 2.12 branch laboratory: one frozen physical state, many candidate contacts executed from it with the exact play rules of Phase 2.10b
(play29.Collector.walk for the arm's inverse kinematics, play29.Collector.rollout for the closed-loop intention, back-off and settling).

Every candidate is logged through the transfer funnel  proposed -> instantiated (tool-specific waypoints) -> IK-feasible -> executed -> contacted ->
realised mode -> settled effect, with the per-tick joint positions, object pose and simulated contact forces needed for exact replay videos.
Used by E1 (paired source-tool / new-tool contact transfer), E3 (face-change opportunities)."""
from __future__ import annotations

import argparse, json, os, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.bench210b.atlas210b import MODES, mode_of
from opportunistic_play.common import split_file, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.planning.eval28 import settle
from opportunistic_play.play.play210b import SPLITS, Collector210b


def play_args(asset, tool, arm="A", seed=0):
    """The Phase 2.10b play defaults (play210b.main), as a namespace."""
    return argparse.Namespace(asset=asset, tool=tool, arm=arm, budget=0, seed=seed, out="", wm="results/oplay210/wm/c5w", library="results/oplay210/lib/archive.npz",
                              atlas="results/oplay210b/atlas/atlas.npz", value="results/oplay210b/value/v1", splits=str(SPLITS), k=8, pool=30, decisions=6, settle=14, p_hold=0.25, mix="{}",
                              reflex=2, scale="", scene_limit=150.0, fixtures="mixed", eval_pool=False, select="uniform", pom=None, scenes="mixed")


def jsonable(th):
    return {k: (np.asarray(v).tolist() if isinstance(v, (np.ndarray, list, tuple)) else (jsonable(v) if isinstance(v, dict) else v)) for k, v in th.items()}


def unjson(th):
    return {k: (np.asarray(v, float) if isinstance(v, list) and v and not isinstance(v[0], dict) else (unjson(v) if isinstance(v, dict) else v)) for k, v in th.items()}


def forces(m):
    out = {}
    for pair in ("robot", "step"):
        C = [c for c in m["contacts"] if c["pair"] == pair]
        if not C:
            out[pair] = None; continue
        J = np.array([c["J"] for c in C]); f = sum(c["n"] * c["J"] for c in C) * 500.0; x = (np.array([c["x"] for c in C]) * J[:, None]).sum(0) / max(J.sum(), 1e-12)
        out[pair] = [round(float(J.sum() * 500.0), 2)] + [round(float(v), 2) for v in f] + [round(float(v), 4) for v in x]
    return out


class Lab(Collector210b):
    def __init__(self, st, tool):
        a = play_args(st["asset"], tool); split = json.loads(split_file().read_text()); super().__init__(a, split); self.st = st

    def open(self):
        """Build the frozen state with this tool: same object, start pose, origin and fixture; settle; the play planner (oracle policy shell)."""
        from opportunistic_play.planning.mpc28 import make_planner
        st = self.st; a = self.a; rng = np.random.default_rng(st["seed"]); self.sc = sc = dict(fixtures=st["boxes"], xy=st["origin_xy"], q_start_xyzw=st["q_start_xyzw"])
        fx = [dict(name=f"fx{i}", center=b["center"], half=b["half"], yaw=b["yaw"], mu=b["mu"]) for i, b in enumerate(st["boxes"])] or None
        self.env = env = make_env(a.tool, step=False, object_spec=self.spec, fixtures=fx); self.u = u = env.unwrapped; self.mask = self.g.fixed_aperture is not None; q = st["q_start_xyzw"]
        u.set_start(np.array([*st["origin_xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(st["seed"])); ok, _ = settle(env, u); self.m = m = u.measure(); self.start_ok = bool(ok)
        self.pl = pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=self.mask)
        pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; agg = aggregate_pairs(m); pl.z_rest = float(m["p"][2]); pl.gen.env_contact_normal = None
        self.Rc = wxyz_to_R(m["q"]); self.R_goal = self.intention(rng, self.Rc); self.saved = u.get_state_dict(); self.rng = rng
        self.buf = None; orig = env.step

        def step(act):                                                         # per-tick log for exact replay videos (joint positions, object pose, contact forces)
            out = orig(act)
            if self.buf is not None:
                mm = u.measure(); self.buf["qpos"].append(np.round(np.asarray(u.agent.robot.get_qpos()[0].cpu().numpy(), float), 5)); self.buf["p"].append(np.round(np.asarray(mm["p"], float), 5))
                self.buf["q"].append(np.round(np.asarray(mm["q"], float), 5)); self.buf["F"].append(forces(mm))
            return out
        env.step = step
        return self

    def close(self):
        self.env.close()

    def sample_pool(self, n):
        return [self.pl.gen.sample_theta(self.m, self.rng) for _ in range(n)]

    def branch(self, th):
        """One candidate from the saved state through the funnel; returns (record, per-tick log or None)."""
        pl, m = self.pl, self.m; t0 = time.time()
        self.u.set_state_dict(self.saved)                                       # every candidate starts from the identical saved state (robot included)
        c = pl.gen.instantiate(m, unjson(th), source="e1")
        if c is None:
            return dict(stage="instantiate"), None
        qp = self.walk(pl, c, m)
        if qp is None:
            return dict(stage="ik"), None
        q0 = np.asarray(self.u.agent.robot.get_qpos()[0].cpu().numpy(), float)
        self.buf = dict(qpos=[], p=[], q=[], F=[]); rec, tl, e1, e2 = self.rollout(pl, c, self.saved, self.R_goal, qp, self.sc, self.mask); log = self.buf; self.buf = None
        eff = rec["effect"]; contact = eff["contact"] > 0; mode = mode_of(rec["graph"], eff) if contact else "no contact"
        hi = sum(1 for f in log["F"] if f.get("robot") and f["robot"][0] > 45.0)
        out = dict(stage="executed", contact=bool(contact), mode=mode, tip_onset=bool(eff["tilt_peak"] >= 25.0), face_change=bool(eff["tilt_settled"] >= 25.0), tilt_peak=round(float(eff["tilt_peak"]), 2),
                   tilt_settled=round(float(eff["tilt_settled"]), 2), fixture_contact=bool(eff["env"]), peak_force=round(float(eff["force"]), 1), high_force_ticks=int(hi), ticks=int(eff["ticks"] + eff.get("settle_ticks", 0)),
                   reason=rec["reason"], graph=rec["graph"], wps=[[np.asarray(w[0], float).round(4).tolist(), np.asarray(w[1].as_quat(), float).round(5).tolist()] for w in c["wps"]], n_nav=int(c["meta"].get("n_nav", 0)), wall=round(time.time() - t0, 1))
        return out, log


def atomic(path, obj):
    tmp = Path(str(path) + ".tmp"); tmp.write_text(json.dumps(obj, default=lambda x: x.item() if hasattr(x, "item") else (x.tolist() if hasattr(x, "tolist") else str(x)))); os.replace(tmp, path)
