"""Phase 3.8 L1 closed-loop imagination: the v38 primitive executor (prims38.Prim38) runs on observations PREDICTED by the tick model
(GeomWM31), so no realised future action is used (instructions §2 / §7.2). One executor copy per ensemble member: member k's predicted state
feeds its own executor, whose action feeds member k's next step, giving M imagined segment endpoints (between-member spread = epistemic
proxy). Predicted measurements are reconstructed from the model state: object pose/velocity, TCP pose, tool pose through the frozen T_GT,
contact flags from the contact head (robot / table / fixture), contact point = the tool's working-face point, contact normal = the
primitive's approach direction, force = the force head. Joint state is not predicted (the executor does not read it); the IK feasibility of the
imagined path is checked afterwards by the planner. Open-loop mismatch is measured by comparing with the simulator in scripts/v38/gateB38.py."""
from __future__ import annotations

import copy

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz
from opportunistic_play.contacts.extract import PAIR_IDX
from opportunistic_play.models import so3
from opportunistic_play.models.wm28 import OUT
from opportunistic_play.phase38.prims38 import Prim38

PI = PAIR_IDX


def measure_from_state(s, k, com_b, T_GT, prim, pc, pf, m0):
    """Member k of the batched model state -> a measurement dict for the executor."""
    cR = s["cR"][k].cpu().numpy(); com = s["com"][k].cpu().numpy(); p = com - cR @ com_b; q = R_to_wxyz(R.from_matrix(cR)); tp = s["tp"][k].cpu().numpy(); tR = s["tR"][k].cpu().numpy()
    T_WG = np.eye(4); T_WG[:3, :3] = tR; T_WG[:3, 3] = tp; T_WT = T_WG @ T_GT; act = pc[k] > 0.5; F = float(np.expm1(max(pf[k], 0.0)))
    agg = dict(active=np.array([act[0], act[1], act[2]], bool), J=np.array([F if act[0] else 0.0, 1.0 if act[1] else 0.0, 1.0 if act[2] else 0.0]), x_w=np.full((3, 3), np.nan), n_w=np.full((3, 3), np.nan), v_rel_t=np.zeros(3))
    if act[0] and prim.prepared:
        fp = tp + tR @ prim.fp_tcp; agg["x_w"][0] = fp; agg["n_w"][0] = prim.a_w
    m = dict(p=p, q=q, v=s["cv"][k].cpu().numpy(), w=s["cw"][k].cpu().numpy(), tcp_p=tp, tcp_q=R_to_wxyz(R.from_matrix(tR)), tcp_v=s["tv"][k].cpu().numpy(), tcp_w=s["tw"][k].cpu().numpy(), tool_p=T_WT[:3, 3], tool_q=R_to_wxyz(R.from_matrix(T_WT[:3, :3])), T_GT=T_GT, qpos=m0["qpos"], jaw_cmd=m0.get("jaw_cmd", 1.0), contacts=[], retained=True)
    return m, agg


@torch.no_grad()
def imagine(wm, m0, step_geom, u, geom, obj, bx, H=160, cfg=None):
    """Imagine the execution of primitive u from measurement m0 with the tick model. Returns per-member endpoint dicts and the per-tick trace."""
    wm.net.eval(); d = wm.dev; M = wm.n_members; st = wm.state_from_measure(m0, step_geom); s = {k: v[None].expand(M, *v.shape).clone() for k, v in st.items()}
    com_b = np.asarray(wm.O["com"][int(st["oid"])], float); T_GT = np.asarray(m0["T_GT"], float); prims = []
    for k in range(M):
        pr = Prim38(u, geom, obj, bx, cfg); ok, why = pr.prepare(m0); prims.append(pr if ok else None)
    if all(p is None for p in prims):
        return None, dict(why=why)
    pc = np.zeros((M, 3)); pf = np.zeros(M); trace = []; done = [p is None for p in prims]; ends = [None] * M; m_k = [m0] * M
    for h in range(H):
        acts = np.zeros((M, 7), np.float32)
        for k, pr in enumerate(prims):
            if pr is None or done[k]:
                continue
            a, info = pr.step(m_k[k], agg_k[k] if h > 0 else dict(active=np.zeros(3, bool), J=np.zeros(3), x_w=np.full((3, 3), np.nan), n_w=np.full((3, 3), np.nan), v_rel_t=np.zeros(3)))
            if pr.done:
                done[k] = True; ends[k] = dict(info, m=m_k[k]); continue
            acts[k] = a
        if all(done):
            break
        s, y = wm.step_members(s, torch.as_tensor(acts, device=d), hard=True); pc = torch.sigmoid(y[:, OUT["contact"][0]:OUT["contact"][1]]).cpu().numpy(); pf = y[:, OUT["force"][0]].cpu().numpy()
        agg_k = [None] * M
        for k, pr in enumerate(prims):
            if pr is None or done[k]:
                continue
            m_k[k], agg_k[k] = measure_from_state(s, k, com_b, T_GT, pr, pc, pf, m0)
        trace.append(dict(h=h, cR=s["cR"].cpu().numpy().copy(), com=s["com"].cpu().numpy().copy(), tp=s["tp"].cpu().numpy().copy(), pc=pc.copy(), phase=[None if p is None else p.phase for p in prims]))
    for k, pr in enumerate(prims):
        if pr is not None and not done[k]:
            pr._finish("timeout", "imagine_H"); ends[k] = dict(pr.info(), m=m_k[k])
    return ends, dict(trace=trace, H=h + 1)


def endpoint_summary(ends, m0, com_b):
    """Per-member settled object rotation (rotvec, object frame at start), position delta, duration, endpoint type; None members skipped."""
    R0 = R.from_quat(np.roll(np.asarray(m0["q"]), -1)); out = []
    for e in ends:
        if e is None:
            continue
        Rk = R.from_quat(np.roll(np.asarray(e["m"]["q"]), -1)); out.append(dict(rotvec=(R0.inv() * Rk).as_rotvec(), dp=R0.inv().apply(np.asarray(e["m"]["p"]) - np.asarray(m0["p"])), ticks=e["t"], endpoint=e["endpoint"], reason=e["reason"], theta_max_deg=e["theta_max_deg"]))
    return out
