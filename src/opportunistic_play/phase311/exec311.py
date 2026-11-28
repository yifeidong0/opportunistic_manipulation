"""Phase 3.11 executor wrapper with the FULL Phase 3.8 segment-record schema (exec38.run_primitive: graph q0/q1/q2, p0/p1/p2, tcp0/tcp1, end
state incl. contact flags, effect, events) for every v311 family, so that collection, the macro-segment dataset (seg311), model validation
and the controller share one executor contract:
  tpivot / hpivot / seat / poke / slide / recontact -> phase38.prims38.Prim38   (version PRIMS38_SHA)
  yawarc                                          -> phase311.yaw311b.YawArc311b (yawarc_v1b: tighter slide limits)
  eflip5                                          -> phase311.edge311.EdgeFlip311 (eflip_v5.1: yaw alignment + transport + v4 lift)
  eflip                                           -> phase310.edge310d.EdgeFlip310d (eflip_v4)
  rand                                            -> phase311.rand311.RandInteract311 (rand_v1)
saved = snapshot to restore first (branching), or None = run from the current state (deployment, verification).
u_vec311(u): the Phase 3.8 22-dim parameter vector (yawarc encoded on the pivot slot, rand on poke, eflip / eflip5 on slide with Phi; for
eflip5 the push-direction slots carry side_b, the body face to end up down) + 6 dims [is_yawarc, is_eflip(any version), is_rand, yaw_sign,
overhang_frac | T/30, y_frac | sig | 1 for eflip5]."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.common import R_to_wxyz, geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs, label_modes
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, robot_force
from opportunistic_play.phase38.exec38 import TickLog, kin_walk, tilt_between
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38, u_json, u_vec

EXEC311_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
PI = PAIR_IDX
FAMILIES311 = ("tpivot", "hpivot", "seat", "poke", "slide", "recontact", "yawarc", "eflip", "rand", "eflip5")
VERSIONS = dict(yawarc="yawarc_v1b", eflip="eflip_v4", rand="rand_v1", eflip5="eflip_v5.1")
N_U311 = 28


def make_prim(uu, geom, obj, bx, u_env):
    f = uu["family"]
    if f == "eflip5":
        from opportunistic_play.phase311.edge311 import EdgeFlip311
        return EdgeFlip311(dict(uu), geom, obj, bx, u_env)
    if f == "eflip":
        from opportunistic_play.phase310.edge310d import EdgeFlip310d
        return EdgeFlip310d(dict(uu), geom, obj, bx, u_env)
    if f == "yawarc":
        from opportunistic_play.phase311.yaw311b import YawArc311b
        return YawArc311b(dict(uu), geom, obj, bx)
    if f == "rand":
        from opportunistic_play.phase311.rand311 import RandInteract311
        return RandInteract311(dict(uu), geom, obj, bx)
    return Prim38({k: v for k, v in uu.items() if k not in ("tag", "yaw_sign")}, geom, obj, bx)


def u_vec311(u):
    f = u["family"]; base = dict(u)
    if f in ("eflip", "eflip5"):
        base = dict(family="slide", s=[0, 0, 0], a=[0, 0, 0], d=(list(u["side_b"]) if f == "eflip5" else [0, -1.0, 0]), psi=0.0, delta=0.0, ms=float(u.get("lift_ms", 0.5)), Phi=float(u.get("Phi", 0.0)), L=0.0)
    elif f == "yawarc":
        base = dict(u, family="tpivot")
    elif f == "rand":
        base = dict(u, family="poke")
    v = np.zeros(N_U311, np.float32); v[:22] = u_vec(base)
    v[22] = float(f == "yawarc"); v[23] = float(f in ("eflip", "eflip5")); v[24] = float(f == "rand"); v[25] = float(u.get("yaw_sign", 0.0))
    v[26] = float(u.get("overhang_frac", 0.0)) if f in ("eflip", "eflip5") else (float(u.get("T", 0)) / 30.0 if f == "rand" else 0.0)
    v[27] = (float(u.get("y_frac", 0.0)) if f == "eflip" else (1.0 if f == "eflip5" else (float(u.get("sig", 0.0)) if f == "rand" else 0.0)))
    return v


def run_prim_full(env, u_env, geom, obj, bx, uu, saved=None, cfg=None, reflex=True, log=True, max_ticks=450):
    if saved is not None:
        u_env.set_state_dict(saved); u_env.agent.controller.reset()
    m = u_env.measure(); agg = aggregate_pairs(m); md, _ = label_modes(None, agg, m["w"], DT); pv = agg
    prim = make_prim(uu, geom, obj, bx, u_env); ok, why = prim.prepare(m); R0 = wxyz_to_R(m["q"]); q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy(); tcp0 = (np.asarray(m["tcp_p"], float).copy(), np.asarray(m["tcp_q"], float).copy())
    fam = uu["family"]; base = dict(family=fam, tag=uu.get("tag", fam), u=u_json(prim.u), version=VERSIONS.get(fam, PRIMS38_SHA), exec311=EXEC311_SHA, entry_ok=bool(ok), entry_why=why, q0=q0.tolist(), p0=p0.tolist(), tcp0=[tcp0[0].tolist(), tcp0[1].tolist()], qpos0=np.asarray(m["qpos"], float).round(5).tolist(),
                                     in_contact0=bool(agg["active"][PI["robot"]]), step_contact0=bool(agg["active"][PI["step"]]), restored=saved is not None)
    if not ok:
        return dict(base, endpoint="entry_fail", reason=why, ticks=0, settle_ticks=0, charged=0, events=[]), None, None
    if getattr(prim, "wps", None) and not kin_walk(u_env, prim.wps, m):
        return dict(base, endpoint="entry_fail", reason="kin", ticks=0, settle_ticks=0, charged=0, events=[]), None, None
    tl = TickLog() if log else None; safety = SafetyMonitor(); safety.reset(); rfx = MedianReflex(); nrc = 0; envc = False; fmax = 0.0; peak = 0.0; reason = None; q1 = p1 = tcp1 = None; seq = []; n = 0
    if tl:
        tl.state(m, agg, md, prim.phase, 0)
    while not prim.done and reason is None and n < max_ticks:
        a, info = prim.step(m, agg)
        if prim.done:
            break
        a = np.asarray(a, np.float32); a = rfx(a, m) if reflex else a; env.step(torch.as_tensor(a)[None]); n += 1; m = u_env.measure(); agg = aggregate_pairs(m); md, _ = label_modes(pv, agg, m["w"], DT); pv = agg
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
    elif not prim.done:
        prim._finish("timeout", "max_ticks")
    info = prim.info(); q2 = np.asarray(m["q"], float); p2 = np.asarray(m["p"], float)
    if q1 is None:
        q1, p1, tcp1 = q2.copy(), p2.copy(), (np.asarray(m["tcp_p"], float).copy(), np.asarray(m["tcp_q"], float).copy())
    rest = bool(np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15); st_ = int(info.get("settle_ticks", 0)); n_core = int(n - st_)
    pre_p = getattr(prim, "pre_p", None); Rt = getattr(prim, "Rt", None)
    rec = dict(base, endpoint=prim.endpoint, reason=prim.reason, ticks=n_core, settle_ticks=st_, charged=int(n), events=[f"{t}:{e}" for t, e in prim.events], theta_max_deg=float(info.get("theta_max_deg", 0.0)), theta_rel_deg=info.get("theta_rel_deg"), th_crit_deg=info.get("th_crit_deg"), support_slide_mm=info.get("support_slide_mm"), delta_end=info.get("delta"), handoff=bool(info.get("handoff", False)), F_max=float(fmax),
               effect=dict(contact=nrc, env=bool(envc), force=float(fmax), tilt_end=tilt_between(R0, wxyz_to_R(q1)), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=float(peak), rest=rest, ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq="".join(seq)),
               graph=dict(q0=q0.tolist(), p0=p0.tolist(), q1=q1.tolist(), p1=p1.tolist(), q2=q2.tolist(), p2=p2.tolist(), pre_p=(np.asarray(pre_p, float).tolist() if pre_p is not None else None), pre_q=(np.asarray(R_to_wxyz(Rt), float).tolist() if Rt is not None else None)),
               end=dict(tcp_p=np.asarray(m["tcp_p"], float).round(5).tolist(), tcp_q=np.asarray(m["tcp_q"], float).round(5).tolist(), qpos=np.asarray(m["qpos"], float).round(5).tolist(), v=np.asarray(m["v"], float).round(4).tolist(), w=np.asarray(m["w"], float).round(4).tolist(), in_contact=bool(agg["active"][PI["robot"]]), step_contact=bool(agg["active"][PI["step"]]), table_contact=bool(agg["active"][PI["table"]])),
               tcp1=[tcp1[0].tolist(), tcp1[1].tolist()], safety=reason)
    return rec, (tl.arrays() if tl else None), (u_env.get_state_dict() if reason is None else None)
