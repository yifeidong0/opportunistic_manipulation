"""Phase 3.8 execution wrapper: runs ONE primitive (phase38/prims38.Prim38) from a saved simulator state with the common safety monitor and
force reflex, logs the tick trajectory in the Phase 3.1 shard format (so the tick model loader reads it unchanged) plus the executor phase per
tick, and returns the segment record used by the collector, the macro model and the probes. Charged ticks = every simulated tick (navigation,
acquisition, core, release, settle). Nothing here places the object."""
from __future__ import annotations

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs, contact_tokens, label_modes
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, robot_force
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38, u_json

PI = PAIR_IDX
SAVE = ("cube_p", "cube_q", "cube_v", "cube_w", "tcp_p", "tcp_q", "tcp_v", "tcp_w", "tokens", "modes", "agg_J", "action", "qpos", "tool_p", "tool_q", "tool_v", "tool_w", "T_GT", "retained", "jaw_cmd")


def tilt_between(R0, R1):
    g = np.array([0, 0, -1.0]); a = R0.inv().apply(g); b = R1.inv().apply(g); return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a, b)), a @ b)))


def kin_walk(u, wps, m):
    """IK walk of the navigation waypoints from the current joints (same rule as MPC28._kin_ok): False when a step has no solution, needs a joint jump > 0.6 rad or ends within 0.03 rad of a limit."""
    from mani_skill.utils.structs.pose import Pose
    ctrl = u.agent.controller.controllers["arm"]; k = ctrl.kinematics; root = ctrl.root_link.pose.inv(); q = u.agent.robot.get_qpos().clone(); lim = u.agent.robot.get_qlimits()[0, :7].cpu().numpy(); p = np.asarray(m["tcp_p"], float); Rr = wxyz_to_R(m["tcp_q"])
    for x in wps:
        pw = np.asarray(x[0], float); rv = (x[1] * Rr.inv()).as_rotvec(); n = int(np.ceil(max(np.linalg.norm(pw - p) / 0.03, np.linalg.norm(rv) / 0.15, 1.0)))
        for i in range(1, n + 1):
            pi = p + (pw - p) * i / n; Ri = R.from_rotvec(rv * i / n) * Rr; sol = k.compute_ik(root * Pose.create_from_pq(torch.as_tensor(pi, dtype=torch.float32)[None], torch.as_tensor(R_to_wxyz(Ri), dtype=torch.float32)[None]), q)
            if sol is None:
                return False
            a = sol[0, :7].cpu().numpy()
            if np.minimum(a - lim[:, 0], lim[:, 1] - a).min() < 0.03 or np.abs(a - q[0, :7].cpu().numpy()).max() > 0.6:
                return False
            q[0, :7] = sol[0, :7]
        p, Rr = pw, x[1]
    return True


class TickLog:
    def __init__(self):
        self.d = {k: [] for k in SAVE if k != "action"}; self.actions = []; self.phase = []; self.prim_t = []

    def state(self, m, agg, modes, phase, t):
        d = self.d
        for k, v in (("cube_p", m["p"]), ("cube_q", m["q"]), ("cube_v", m["v"]), ("cube_w", m["w"]), ("tcp_p", m["tcp_p"]), ("tcp_q", m["tcp_q"]), ("tcp_v", m["tcp_v"]), ("tcp_w", m["tcp_w"]), ("qpos", m["qpos"]), ("tool_p", m["tool_p"]), ("tool_q", m["tool_q"]), ("tool_v", m["tool_v"]), ("tool_w", m["tool_w"])):
            d[k].append(np.asarray(v, np.float32))
        d["tokens"].append(contact_tokens(agg, modes)); d["modes"].append(np.asarray(modes)); d["agg_J"].append(np.asarray(agg["J"], np.float32)); d["T_GT"].append(np.asarray(m["T_GT"], np.float32).reshape(16)); d["retained"].append(float(m.get("retained", True))); d["jaw_cmd"].append(float(m.get("jaw_cmd", 1.0)))
        self.phase.append(phase); self.prim_t.append(t)

    def arrays(self):
        out = {k: np.asarray(v) for k, v in self.d.items()}; out["action"] = np.asarray(self.actions, np.float32).reshape(-1, 7); out["phase"] = np.asarray(self.phase); out["prim_t"] = np.asarray(self.prim_t, np.int32); return out


def run_primitive(env, u_env, geom, obj, bx, u, saved, cfg=None, reflex=True, log=True):
    """Execute primitive parameters u from the saved state. Returns (record, trajectory arrays or None, end state dict or None)."""
    u_env.set_state_dict(saved); u_env.agent.controller.reset(); m = u_env.measure(); agg = aggregate_pairs(m); md, _ = label_modes(None, agg, m["w"], DT); pv = agg
    prim = Prim38(u, geom, obj, bx, cfg); ok, why = prim.prepare(m); R0 = wxyz_to_R(m["q"]); q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy(); tcp0 = (np.asarray(m["tcp_p"], float).copy(), np.asarray(m["tcp_q"], float).copy())
    base = dict(family=u["family"], u=u_json(prim.u), version=PRIMS38_SHA, entry_ok=bool(ok), entry_why=why, q0=q0.tolist(), p0=p0.tolist(), tcp0=[tcp0[0].tolist(), tcp0[1].tolist()], qpos0=np.asarray(m["qpos"], float).round(5).tolist(), in_contact0=bool(agg["active"][PI["robot"]]), step_contact0=bool(agg["active"][PI["step"]]))
    if not ok:
        return dict(base, endpoint="entry_fail", reason=why, ticks=0, settle_ticks=0, charged=0, events=[]), None, None
    if not kin_walk(u_env, prim.wps, m):
        return dict(base, endpoint="entry_fail", reason="kin", ticks=0, settle_ticks=0, charged=0, events=[]), None, None
    tl = TickLog() if log else None; safety = SafetyMonitor(); safety.reset(); rfx = MedianReflex(); nrc = 0; envc = False; fmax = 0.0; peak = 0.0; reason = None; q1 = p1 = tcp1 = None; seq = []
    if tl:
        tl.state(m, agg, md, prim.phase, 0)
    while not prim.done and reason is None:
        a, info = prim.step(m, agg)
        if prim.done:
            break
        a = np.asarray(a, np.float32); a = rfx(a, m) if reflex else a; env.step(torch.as_tensor(a)[None]); m = u_env.measure(); agg = aggregate_pairs(m); md, _ = label_modes(pv, agg, m["w"], DT); pv = agg
        if tl:
            tl.actions.append(a); tl.state(m, agg, md, prim.phase, prim.t)
        nrc += int(bool(agg["active"][PI["robot"]])); envc = envc or bool(agg["active"][PI["step"]]); fmax = max(fmax, float(robot_force(m))); peak = max(peak, tilt_between(R0, wxyz_to_R(m["q"]))); reason = reason or safety.check(m)
        k_ = ("R" if agg["active"][PI["robot"]] else "") + ("T" if agg["active"][PI["table"]] else "") + ("F" if agg["active"][PI["step"]] else "")
        if not seq or seq[-1] != (k_ or "-"):
            seq.append(k_ or "-")
        if q1 is None and prim.phase in ("RELEASE", "SETTLE", "DONE"):
            q1 = np.asarray(m["q"], float).copy(); p1 = np.asarray(m["p"], float).copy(); tcp1 = (np.asarray(m["tcp_p"], float).copy(), np.asarray(m["tcp_q"], float).copy())
    if reason is not None:
        prim._finish("safety", reason)
    info = prim.info(); q2 = np.asarray(m["q"], float); p2 = np.asarray(m["p"], float)
    if q1 is None:
        q1, p1, tcp1 = q2.copy(), p2.copy(), (np.asarray(m["tcp_p"], float).copy(), np.asarray(m["tcp_q"], float).copy())
    rest = bool(np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15); n_core = int(info["t"] - info["settle_ticks"])
    rec = dict(base, endpoint=info["endpoint"], reason=info["reason"], ticks=n_core, settle_ticks=int(info["settle_ticks"]), charged=int(info["t"]), events=[f"{t}:{e}" for t, e in info["events"]], theta_max_deg=info["theta_max_deg"], theta_rel_deg=info["theta_rel_deg"], th_crit_deg=info["th_crit_deg"], support_slide_mm=info["support_slide_mm"], delta_end=info["delta"], handoff=bool(info["handoff"]), F_max=float(fmax),
               effect=dict(contact=nrc, env=bool(envc), force=float(fmax), tilt_end=tilt_between(R0, wxyz_to_R(q1)), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=float(peak), rest=rest, ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq="".join(s if s != "-" else "-" for s in seq)),
               graph=dict(q0=q0.tolist(), p0=p0.tolist(), q1=q1.tolist(), p1=p1.tolist(), q2=q2.tolist(), p2=p2.tolist(), pre_p=np.asarray(prim.pre_p, float).tolist(), pre_q=np.asarray(R_to_wxyz(prim.Rt), float).tolist()),
               end=dict(tcp_p=np.asarray(m["tcp_p"], float).round(5).tolist(), tcp_q=np.asarray(m["tcp_q"], float).round(5).tolist(), qpos=np.asarray(m["qpos"], float).round(5).tolist(), v=np.asarray(m["v"], float).round(4).tolist(), w=np.asarray(m["w"], float).round(4).tolist(), in_contact=bool(agg["active"][PI["robot"]]), step_contact=bool(agg["active"][PI["step"]]), table_contact=bool(agg["active"][PI["table"]])),
               tcp1=[tcp1[0].tolist(), tcp1[1].tolist()], safety=reason)
    return rec, (tl.arrays() if tl else None), (u_env.get_state_dict() if reason is None else None)
