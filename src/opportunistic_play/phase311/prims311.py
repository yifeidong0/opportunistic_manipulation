"""Phase 3.11 primitive repertoire v311 (CLAUDE_INSTRUCTIONS_311 §6): ONE interface over the contact-closed executors that collection,
oracles, model validation and MPC share.

Families (operation names, never object names):
  tpivot / hpivot / seat / poke / slide   Phase 3.8 executors (phase38/prims38.Prim38, unchanged): measured-rotation arcs, moment-sign check,
                                          stall preload, contact reacquisition, post-critical release, settle.
  tpivot (direction-diverse proposals)    the same tpivot executor, proposed in 8 horizontal fall directions (45 deg apart) at the measured
                                          state, so a continuation after a first tip is generated from the measured intermediate support face
                                          and does not depend on the goal-direction heuristic of the old pool (tag 'dirpiv').
  yaw                                     support-preserving eccentric push: the Prim38 'slide' executor at a side-surface point with a large
                                          horizontal lever arm about the vertical through the COM, pushing along the inward normal, short travel;
                                          proposed for both yaw signs (tag 'yaw').
  yawarc                                  contact-closed yaw about the vertical through the COM (phase311/yaw311.YawArc311): the Prim38 PIVOT
                                          controller with a vertical axis, measured-yaw arc, release at the target yaw (tag 'yawarc').
  eflip                                   table-edge flip (phase310/edge310d.EdgeFlip310d, v4): push toward the reachable edge until a safe
                                          overhang with the COM >= 2.5 cm inside, back off, go below the table plane only outside the footprint,
                                          lift the overhang from below about the inner bottom edge, release, settle. Offered at every node; its
                                          own feasibility gate (extent across the edge, overhang, reachable under-object contact) refuses
                                          infeasible states.
run_prim(...) executes any of them from a saved simulator state with the common safety monitor and force reflex and returns the Phase 3.8
segment record (endpoint, charged ticks, events, effect, graph q0/p0/q2/p2) plus the tick log; 'family' and 'tag' identify the proposal.
Version: PRIMS311_SHA (sha256 of this file) + the executor hashes."""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import torch

from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs, label_modes
from opportunistic_play.envs.robot_controller import DT, MedianReflex, SafetyMonitor, robot_force
from opportunistic_play.phase38.exec38 import TickLog, kin_walk, run_primitive, tilt_between
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, Prim38, propose, u_json

PRIMS311_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
PI = PAIR_IDX
NEW_TAGS = ("dirpiv", "yaw", "yawarc", "eflip")


def _unit(v):
    v = np.asarray(v, float); n = float(np.linalg.norm(v)); return v / n if n > 1e-12 else v


def _ok(u_env, pr, m):
    ok, why = pr.prepare(m)
    if not ok:
        return False, why
    if not kin_walk(u_env, pr.wps, m):
        return False, "kin"
    return True, "ok"


def dir_pivots(m, g, obj, bx, u_env, rng, n_dirs=8, per_dir=2):
    """tpivot proposals in n_dirs horizontal fall directions (world), per_dir contact samples each; entry + IK-walk filtered."""
    out = []; rej = {}
    th0 = float(rng.uniform(0, 2 * np.pi / n_dirs))
    for k in range(n_dirs):
        th = th0 + 2 * np.pi * k / n_dirs; d = np.array([np.cos(th), np.sin(th), 0.0])
        props = propose("tpivot", m, g, obj, bx, rng, n=per_dir * 3, d_w=d)
        props = [uu for uu in props if abs(float(np.arctan2(*(wxyz_to_R(m["q"]).apply(uu["d"])[[1, 0]])) - th + np.pi) % (2 * np.pi) - np.pi) < 0.5][:per_dir] or props[:per_dir]
        for uu in props:
            uu = dict(uu, tag="dirpiv"); pr = Prim38(uu, g, obj, bx); ok, why = _ok(u_env, pr, m)
            if ok:
                out.append((uu, pr))
            else:
                rej[why] = rej.get(why, 0) + 1
    return out, rej


def yaw_pushes(m, g, obj, bx, u_env, rng, n=4):
    """Eccentric pushes: side points (|n_z| < 0.35, 20-60 % height) with the largest horizontal lever arm; both yaw signs."""
    Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); Rb = Rc.inv(); P, N = obj.surface_p, obj.surface_n; Pw = Rc.apply(P) + p; Nw = Rc.apply(N)
    com = p + Rc.apply(np.asarray(obj.hull.center_mass, float)); z0 = float(Pw[:, 2].min()); H = float(Pw[:, 2].max()) - z0
    ok = np.where((np.abs(Nw[:, 2]) < 0.35) & (Pw[:, 2] > z0 + 0.2 * H) & (Pw[:, 2] < z0 + 0.6 * H))[0]; out = []; rej = {}
    if not len(ok):
        return out, {"no_side_points": 1}
    dn = -Nw[ok]; dn[:, 2] = 0.0; dn = dn / np.maximum(np.linalg.norm(dn, axis=1, keepdims=True), 1e-9); r = Pw[ok] - com; r[:, 2] = 0.0; tz = np.cross(r, dn)[:, 2]
    for sign in (1.0, -1.0):
        cand = ok[np.argsort(-sign * tz)][: max(3, len(ok) // 6)]; picks = rng.choice(cand, size=min(n // 2, len(cand)), replace=False)
        for i in picks:
            d = -Nw[i].copy(); d[2] = 0.0; d = _unit(d); a_w = _unit(-Nw[i] + rng.normal(0, 0.05, 3)); a_w[2] = min(a_w[2], 0.2)
            uu = dict(family="slide", tag="yaw", yaw_sign=sign, s=P[i].copy(), a=Rb.apply(_unit(a_w)), d=Rb.apply(d), psi=float(rng.uniform(-np.pi, np.pi)), delta=float(rng.uniform(0.004, 0.010)), ms=0.5, Phi=0.0, L=float(rng.uniform(0.03, 0.07)), version=PRIMS38_SHA)
            pr = Prim38(uu, g, obj, bx); okk, why = _ok(u_env, pr, m)
            if okk:
                out.append((uu, pr))
            else:
                rej[why] = rej.get(why, 0) + 1
    return out, rej


def yaw_arcs(m, g, obj, bx, u_env, rng):
    from opportunistic_play.phase311.yaw311 import YawArc311, propose_yawarc
    out = []; rej = {}
    for uu in propose_yawarc(m, g, obj, bx, rng):
        pr = YawArc311(uu, g, obj, bx); okk, why = _ok(u_env, pr, m)
        if okk:
            out.append((uu, pr))
        else:
            rej[why] = rej.get(why, 0) + 1
    return out, rej


def eflips(m, g, obj, bx, u_env, rng, phis=(100.0,)):
    from opportunistic_play.phase310.edge310d import EdgeFlip310d
    out = []; rej = {}
    for phi in phis:
        uu = dict(family="eflip", tag="eflip", Phi=float(np.radians(phi)), overhang_frac=0.35, y_frac=0.75, version="eflip_v4")
        pr = EdgeFlip310d(uu, g, obj, bx, u_env); ok, why = pr.prepare(m)
        if ok and pr.phase == "PUSH" and not kin_walk(u_env, pr.wps, m):
            ok, why = False, "kin"
        if ok:
            out.append((dict(uu), pr))
        else:
            rej[why.split(":")[0]] = rej.get(why.split(":")[0], 0) + 1
    return out, rej


def pool(planner, m, agg, rng, kind="new"):
    """Candidate pool at a measured state. kind='old': the anchor's route proposals (Planner38._proposals, goal-direction biased);
    'new': old + direction-diverse pivots + yaw pushes + edge flip. Returns (cands, stats) with per-family counts and rejection reasons."""
    mt, old = planner.pool(m, agg); cands = [(dict(uu, tag=uu.get("tag", "old")), pr) for uu, pr in old]; stats = dict(old=len(old), rej={})
    if kind == "new":
        for name, fn in (("dirpiv", lambda: dir_pivots(m, planner.g, planner.obj, planner.bx, planner.u, rng)), ("yaw", lambda: yaw_pushes(m, planner.g, planner.obj, planner.bx, planner.u, rng)), ("yawarc", lambda: yaw_arcs(m, planner.g, planner.obj, planner.bx, planner.u, rng)), ("eflip", lambda: eflips(m, planner.g, planner.obj, planner.bx, planner.u, rng))):
            c, r = fn(); cands += c; stats[name] = len(c); stats["rej"][name] = r
    return cands, stats


def make_prim(uu, geom, obj, bx, u_env):
    if uu["family"] == "eflip":
        from opportunistic_play.phase310.edge310d import EdgeFlip310d
        return EdgeFlip310d(dict(uu), geom, obj, bx, u_env)
    if uu["family"] == "yawarc":
        from opportunistic_play.phase311.yaw311 import YawArc311
        return YawArc311(dict(uu), geom, obj, bx)
    return Prim38({k: v for k, v in uu.items() if k not in ("tag", "yaw_sign")}, geom, obj, bx)


def run_prim(env, u_env, geom, obj, bx, uu, saved=None, log=True, max_ticks=450):
    """Execute a v311 proposal closed-loop with the common safety monitor and median reflex. saved = simulator state to restore first
    (snapshot branching in oracles), or None to run from the current state (deployed setting, route verification: no restore).
    Returns (segment record in the exec38 schema + family/tag, tick log or None, end state or None on a safety stop)."""
    from opportunistic_play.common import R_to_wxyz
    if saved is not None:
        u_env.set_state_dict(saved); u_env.agent.controller.reset()
    m = u_env.measure(); agg = aggregate_pairs(m); md, _ = label_modes(None, agg, m["w"], DT); pv = agg
    prim = make_prim(uu, geom, obj, bx, u_env); ok, why = prim.prepare(m); R0 = wxyz_to_R(m["q"]); q0 = np.asarray(m["q"], float).copy(); p0 = np.asarray(m["p"], float).copy()
    base = dict(family=uu["family"], tag=uu.get("tag", "old"), u=u_json(prim.u), version=({"eflip": "eflip_v4", "yawarc": "yawarc_v1"}.get(uu["family"], PRIMS38_SHA)), prims311=PRIMS311_SHA, entry_ok=bool(ok), entry_why=why, q0=q0.tolist(), p0=p0.tolist(), restored=saved is not None)
    if not ok:
        return dict(base, endpoint="entry_fail", reason=why, ticks=0, settle_ticks=0, charged=0, events=[]), None, None
    if getattr(prim, "wps", None) and not kin_walk(u_env, prim.wps, m):
        return dict(base, endpoint="entry_fail", reason="kin", ticks=0, settle_ticks=0, charged=0, events=[]), None, None
    tl = TickLog() if log else None; safety = SafetyMonitor(); safety.reset(); rfx = MedianReflex(); reason = None; nrc = 0; envc = False; fmax = 0.0; peak = 0.0; n = 0; seq = []
    if tl:
        tl.state(m, agg, md, prim.phase, 0)
    while not prim.done and reason is None and n < max_ticks:
        a, info = prim.step(m, agg)
        if prim.done:
            break
        a = rfx(np.asarray(a, np.float32), m); env.step(torch.as_tensor(a)[None]); n += 1; m = u_env.measure(); agg = aggregate_pairs(m); md, _ = label_modes(pv, agg, m["w"], DT); pv = agg
        if tl:
            tl.actions.append(a); tl.state(m, agg, md, prim.phase, prim.t)
        nrc += int(bool(agg["active"][PI["robot"]])); envc = envc or bool(agg["active"][PI["step"]]); fmax = max(fmax, float(robot_force(m))); peak = max(peak, tilt_between(R0, wxyz_to_R(m["q"]))); reason = reason or safety.check(m)
        k_ = ("R" if agg["active"][PI["robot"]] else "") + ("T" if agg["active"][PI["table"]] else "") + ("F" if agg["active"][PI["step"]] else "")
        if not seq or seq[-1] != (k_ or "-"):
            seq.append(k_ or "-")
    if reason is not None:
        prim._finish("safety", reason)
    elif not prim.done:
        prim._finish("timeout", "max_ticks")
    info = prim.info(); q2 = np.asarray(m["q"], float); p2 = np.asarray(m["p"], float); rest = bool(np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15)
    rec = dict(base, endpoint=prim.endpoint, reason=prim.reason, ticks=n, settle_ticks=int(info.get("settle_ticks", 0)), charged=n, events=[f"{t}:{e}" for t, e in prim.events], theta_max_deg=float(info.get("theta_max_deg", 0.0)), F_max=float(fmax),
               effect=dict(contact=nrc, env=bool(envc), force=float(fmax), tilt_settled=tilt_between(R0, wxyz_to_R(q2)), tilt_peak=float(peak), rest=rest, ang_settled=float(geodesic_deg(R0, wxyz_to_R(q2))), seq="".join(seq)),
               graph=dict(q0=q0.tolist(), p0=p0.tolist(), q2=q2.tolist(), p2=p2.tolist()), end=dict(tcp_p=np.asarray(m["tcp_p"], float).round(5).tolist(), qpos=np.asarray(m["qpos"], float).round(5).tolist(), v=np.asarray(m["v"], float).round(4).tolist(), w=np.asarray(m["w"], float).round(4).tolist()), safety=reason)
    return rec, (tl.arrays() if tl else None), (u_env.get_state_dict() if reason is None else None)
