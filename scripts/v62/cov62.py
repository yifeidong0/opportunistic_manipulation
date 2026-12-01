"""Phase 6.2 coverage-driven play (docs/cross_effector_wm_6_2/EXECUTION_62.md §2.2; paper Table III, row "Coverage-driven play").

One job = scripts/v61/mpc61.py (same scene, fixtures, physics randomization, v3 candidate generator, controller and recording) with three
run-time hooks, so that the data format is identical to our counterfactual play and the same shard / training pipeline applies:

  starts   draw_variant: N_START start proposals (ordinary, near-fixture and near-edge placements in turn) are drawn and the one whose
           discretized state is least visited for this cell is used (state = support face x yaw bin x planar position bin x support context;
           ties broken at random; a start that could not be used, e.g. an unstable rest pose, adds START_FAIL_W penalty visits to its bin).
  skills   make_pool: the full v3 candidate pool is generated as for the teacher, then ONE candidate is chosen by coverage instead of by task
           cost: score = need(dimension the skill family changes) / sqrt(1 + uses of its skill bin), sampled with p ~ score^BETA; need(d) is
           the visit count of the current value of state dimension d relative to the mean over that dimension's values (> 1: the current
           value is over-visited, so a skill that changes d spreads the visits). Candidates are checked for kinematic feasibility in sampled
           order and the first feasible one is returned, so the pool handed to the controller has exactly one candidate (MAX_TRY None = the whole pool,
           the same pool-wide check the teacher applies; if none is feasible, the decision is spent as 'no_valid_candidate', as for the teacher).
  safety   a push or poke whose nominal end (COM + travel along the push direction) leaves the workspace or reaches the table edge gets
           weight GUARD_W (geometric guard, no simulation; the teacher avoids losses through simulated outcomes instead).
  stuck    after STUCK_N consecutive decisions without a feasible skill the state cannot change, so the remaining decisions of the root skip
           the feasibility checks (saves time only; no transition is lost). Visit counts are updated only when a skill is executed.
  record   with a one-candidate pool, --arm sim --rank-all simulates and records exactly the executed skill (no counterfactual branches);
           run_prim_full is cached so the canonical execution reuses that simulation instead of simulating the same skill twice.
No goal is pursued: the episode runs --max-decisions skills (--stop-rot 0.01 --stop-pos 0.01, never reached) or until the object is lost.

Visit counts: per cell, one JSON file per finished root (results/phase_6_2/cov/counts/<cell>/r<root>.json, written atomically), summed at
job start; a killed job loses only its unfinished root. Every root json carries phase61 (as in our data) and the root's count file records
the start proposal chosen, the skill bins used and the simulation counts.
  bash scripts/v62/q62.sh --cell 043g0_T01 --source teacher --phys train --task reposition --roots 70000 --system T01 \\
      --assets docs/cross_effector_wm_6_1/ASSETS_61.json --grasp 043_phillips_screwdriver:g61_0 --max-decisions 10 <COV_FLAGS> --out ... --branch-out ...
"""
import hashlib, json, math, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "scripts/v61")
import mpc61 as X

M7 = X.M7
ROOT = Path(os.environ.get("P62_ROOT", "results/phase_6_2/cov")); COUNTS = ROOT / "counts"
N_START = 8; NEAR_M = 0.03; BETA = 2.0; MAX_TRY = None; NEED_CLIP = (0.25, 4.0); GUARD_W = 0.05; GUARD_EDGE_M = 0.02; START_FAIL_W = 5; STUCK_N = 2
FAM_DIM = dict(tpivot="face", hpivot="face", eflip5="face", seat="ctx", to_edge="ctx", yawarc="yaw", slide="pos", poke="pos")
DIMS = ("face", "yaw", "pos", "ctx"); NVAL = dict(face=6, yaw=8, pos=9, ctx=3); CTX = ("free", "fixture", "edge")
CUR = dict(cell=None, root=None, k=0); CNT = {}; DELTA = {}; STATS = dict(sims=0, cache_hits=0, kin_rejects=0, pools=0, guarded=0, stuck_skips=0, goal_fallbacks=0)


def _empty():
    return dict(full={}, skill={}, fail={}, **{d: {} for d in DIMS})


def _add(cnt, key, k, n=1):
    cnt[key][k] = cnt[key].get(k, 0) + n


def load_counts(cell):
    c = _empty()
    for f in sorted((COUNTS / cell).glob("r*.json")):
        try:
            D = json.loads(f.read_text())["counts"]
        except Exception:
            continue
        for key, v in D.items():
            for k, n in v.items():
                _add(c, key, k, n)
    return c


# ---------------------------------------------------------------------------- state and skill discretization (no object / tool names)
def _yaw_bin(Rm, face):
    k = (int(face[-1]) + 1) % 3; v = np.asarray(Rm, float)[:, k]; a = math.atan2(v[1], v[0])
    return int(((a + math.pi) / (2 * math.pi)) * 8) % 8


def _rect_dist(xy, b):
    c = np.asarray(b["center"], float)[:2]; h = np.asarray(b["half"], float)[:2]; yw = float(b.get("yaw", 0.0)); d = np.asarray(xy, float)[:2] - c
    ca, sa = math.cos(-yw), math.sin(-yw); loc = np.array([ca * d[0] - sa * d[1], sa * d[0] + ca * d[1]]); return float(np.linalg.norm(np.maximum(np.abs(loc) - h, 0.0)))


def state_bins(Rm, xy, rad, bx, edge_y):
    """(face, yaw bin, position bin, support context) of an object pose; context from the footprint gap to the fixture / table edge."""
    face = M7.face_of(np.asarray(Rm, float)); W = M7.WORKSPACE; x0, x1 = W["x"]; y0, y1 = W["y"]
    ix = int(np.clip((xy[0] - x0) / max(x1 - x0, 1e-6) * 3, 0, 2)); iy = int(np.clip((xy[1] - y0) / max(y1 - y0, 1e-6) * 3, 0, 2))
    ctx = "free"
    if bx and min(_rect_dist(xy, b) for b in bx) - rad < NEAR_M:
        ctx = "fixture"
    elif float(xy[1]) - float(edge_y) - rad < NEAR_M:
        ctx = "edge"
    return dict(face=face, yaw=str(_yaw_bin(Rm, face)), pos=str(3 * ix + iy), ctx=ctx)


def full_key(b):
    return f"{b['face']}|{b['yaw']}|{b['pos']}|{b['ctx']}"


def skill_bin(uu):
    v = uu.get("d") if uu.get("d") is not None else uu.get("a"); fam = uu.get("family", "?")
    if v is None:
        dr = "na"
    else:
        v = np.asarray(v, float).ravel(); oc = int(((math.atan2(v[1], v[0]) + math.pi) / (2 * math.pi)) * 8) % 8; el = "u" if v[2] > 0.3 else ("d" if v[2] < -0.3 else "h"); dr = f"{oc}{el}"
    f = str(uu.get("face", "")); kind = "tip" if f == "tip" else ("side" if f.startswith("side") else ("surf" if f[:1] == "s" and f[1:].isdigit() else "other"))
    return f"{fam}|{dr}|{kind}"


def visit(b):
    for c in (CNT, DELTA):
        _add(c, "full", full_key(b))
        for d in DIMS:
            _add(c, d, b[d])


def need(dim, b):
    cnt = CNT[dim]; n_cur = cnt.get(b[dim], 0); mean = sum(cnt.values()) / NVAL[dim]
    return float(np.clip((n_cur + 1.0) / (mean + 1.0), *NEED_CLIP))


# ---------------------------------------------------------------------------- hooks
def cov_draw_variant(_draw):
    def draw(cell, task, r, source, poses, obj, phys_mode="train", coverage=None):
        best = None; g = np.random.default_rng(int(hashlib.sha256(f"cov62start|{cell}|{task}|{r}".encode()).hexdigest(), 16) % (2 ** 32)); tie = g.random(N_START)
        for k in range(N_START):
            src = ("teacher", "fixture", "edge")[k % 3]; v = _draw(cell, task, int(r) * 64 + k + 1, src, poses, obj, phys_mode, None)
            s = v["start"]; Rm = (R.from_euler("z", s["yaw_deg"], degrees=True) * R.from_quat(poses[int(s["pose_i"]) % len(poses)]["q_xyzw"])).as_matrix()
            f = v["fixture"]; bx = [dict(center=f["center"], half=f["half"], yaw=f["yaw"])] if f["kind"] != "none" else []
            b = state_bins(Rm, s["xy"], float(s["footprint_radius_m"]), bx, X.EDGE_Y); n = CNT["full"].get(full_key(b), 0) + START_FAIL_W * CNT["fail"].get(full_key(b), 0)
            if best is None or (n, tie[k]) < (best[0], tie[best[1]]):                                  # least visited; ties broken at random (seeded)
                best = (n, k, v, b)
        n, k, v, b = best; v = dict(v, root=int(r)); v["cov62"] = dict(proposal=k, n_proposals=N_START, bin=full_key(b), visits_before=int(CNT["full"].get(full_key(b), 0)), source=v.get("source"))
        CUR["start"] = v["cov62"]; return v
    return draw


def off_table(uu, Rm, com, rad):
    """Geometric safety guard (no simulation): a push / poke whose nominal end position (COM + travel along the world push direction) leaves the
    workspace or comes within GUARD_EDGE_M of the table edge. Pivots, flips and pushes to the edge are not guarded (they use the edge on purpose)."""
    if uu.get("family") not in ("slide", "poke") or uu.get("d") is None:
        return False
    dw = np.asarray(Rm, float) @ np.asarray(uu["d"], float).ravel(); h = dw[:2]; nh = float(np.linalg.norm(h))
    if nh < 1e-6:
        return False
    e = np.asarray(com, float)[:2] + h / nh * float(uu.get("L") or 0.0); W = M7.WORKSPACE
    return bool(e[1] - rad < X.EDGE_Y + GUARD_EDGE_M or not (W["x"][0] <= e[0] <= W["x"][1]) or e[1] > W["y"][1])


def cov_make_pool(_pool):
    def make_pool(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com):
        cands = _pool(a, C, m, geom, obj, bx, rng, goal, route, need_prep, face_needed, Rm, com); STATS["pools"] += 1
        if CUR.get("stuck", 0) >= STUCK_N:                                                          # STUCK_N pools in a row had no feasible skill: the state does not change
            STATS["stuck_skips"] += 1; return []                                                    # without an executed skill, so skip the checks for the rest of the root
        q = np.asarray(m["q"], float); rad = X.footprint_radius(obj, np.array([q[1], q[2], q[3], q[0]])); b = state_bins(Rm, np.asarray(com, float)[:2], rad, bx, X.EDGE_Y)
        if not cands:
            CUR["stuck"] = CUR.get("stuck", 0) + 1; return cands
        sc = np.array([need(FAM_DIM.get(uu.get("family"), "pos"), b) / math.sqrt(1.0 + CNT["skill"].get(skill_bin(uu), 0)) for uu in cands]) ** BETA
        sc = sc * np.array([GUARD_W if off_table(uu, Rm, com, rad) else 1.0 for uu in cands]); STATS["guarded"] += int(sum(off_table(uu, Rm, com, rad) for uu in cands))
        g = np.random.default_rng(int(hashlib.sha256(f"cov62|{CUR['cell']}|{CUR['root']}|{CUR['k']}".encode()).hexdigest(), 16) % (2 ** 32)); CUR["k"] += 1
        order = g.choice(len(cands), size=len(cands), replace=False, p=sc / sc.sum()); u_env = C._u_env; pick = None
        for i in order[:MAX_TRY]:
            uu = cands[int(i)]; pr_ = M7.make_prim({k_: v_ for k_, v_ in uu.items() if k_ not in ("route", "stage", "src")}, geom, obj, bx, u_env); ok, _ = pr_.prepare(m)
            if ok and getattr(pr_, "wps", None) and not M7.kin_walk(u_env, pr_.wps, m):
                ok = False
            if ok:
                pick = int(i); break
            STATS["kin_rejects"] += 1
        if pick is None:                                                                            # no feasible skill: the decision is spent ('no_valid_candidate'), as for the teacher
            CUR["stuck"] = CUR.get("stuck", 0) + 1; return []
        CUR["stuck"] = 0; visit(b); kb = skill_bin(cands[pick])                                    # a state counts as visited when a skill is executed from it
        for c in (CNT, DELTA):
            _add(c, "skill", kb)
        return [cands[pick]]
    return make_pool


def _key(uu):
    out = {}
    for k, v in uu.items():
        if k in ("route", "stage", "src", "pert", "sib"):
            continue
        out[k] = np.asarray(v, float).round(6).tolist() if isinstance(v, (list, tuple, np.ndarray)) else (round(float(v), 6) if isinstance(v, (float, np.floating)) else str(v))
    return json.dumps(out, sort_keys=True)


def cached_run_prim(_rpf):
    LAST = {}

    def rpf(env, u, geom, obj, bx, uu, saved=None, cfg=None, reflex=True, log=True, max_ticks=450):
        k = _key(uu)
        if LAST.get("key") == k:                                                                   # canonical execution of the skill simulated just before
            rec, tr, end, st = LAST.pop("val"); LAST.clear(); u.set_state_dict(M7.to_torch(st, u.get_state_dict())); u.agent.controller.reset(); STATS["cache_hits"] += 1
            return rec, tr, end
        out = _rpf(env, u, geom, obj, bx, uu, saved=saved, cfg=cfg, reflex=reflex, log=log, max_ticks=max_ticks); STATS["sims"] += 1
        LAST.clear(); LAST.update(key=k, val=(out[0], out[1], out[2], M7.to_np(u.get_state_dict()))); return out
    return rpf


def cov_goal(_draw_goal):
    """Coverage play is goal-free: the drawn goal only shapes the candidate pool (as for the teacher) and never the choice of skill. A root
    whose goal draw fails (NO_GOAL / NO_GOAL_RULE in mpc57sd) would be dropped although the start is usable, so the goal is redrawn as a
    reposition goal from the same stream instead (DECISIONS_62 E15). Counted in COV62_STATS goal_fallbacks."""
    def draw(task, r, g_rng, com0, R0, obj, bx, edge_y):
        goal, info, rule_failed = _draw_goal(task, r, g_rng, com0, R0, obj, bx, edge_y)
        if goal is not None and not rule_failed:
            return goal, info, rule_failed
        if task != "reposition":
            g2, info2, rf2 = _draw_goal("reposition", r, g_rng, com0, R0, obj, bx, edge_y)
            if g2 is not None and not rf2:
                STATS["goal_fallbacks"] += 1; return g2, dict(info2 or {}, cov62_fallback_from=task), rf2
        return goal, info, rule_failed
    return draw


def cov_run_root(_run):
    def run(a, C, models, r, out_dir, start=None):
        done = (Path(out_dir) / f"root_{int(r):03d}.json").exists(); CUR.update(root=int(r), k=0, start=None, stuck=0); DELTA.clear(); DELTA.update(_empty()); s0 = dict(STATS)
        res = _run(a, C, models, r, out_dir, start)
        if not done and CUR.get("start") and STATS["pools"] == s0["pools"]:                            # the start could not be used (e.g. NO_ROOT): penalize its bin
            for c in (CNT, DELTA):
                _add(c, "fail", CUR["start"]["bin"])
        if not done:
            f = COUNTS / CUR["cell"] / f"r{int(r)}.json"; f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp")
            t.write_text(json.dumps(dict(cell=CUR["cell"], root=int(r), status=res.get("status"), start=CUR.get("start"), counts=DELTA, stats={k: STATS[k] - s0[k] for k in STATS})))
            os.replace(t, f)
        return res
    return run


def main():
    argv = sys.argv[1:]; CUR["cell"] = argv[argv.index("--cell") + 1]; CNT.update(load_counts(CUR["cell"])); DELTA.update(_empty()); _m7_main = M7.main

    def m7_main_cov():                                                                             # called by mpc61.main after its own hooks (v2 pool, contact3, run_root61)
        M7.make_pool = cov_make_pool(M7.make_pool); M7.run_root = cov_run_root(M7.run_root); M7.run_prim_full = cached_run_prim(M7.run_prim_full)
        M7.draw_goal57 = cov_goal(M7.draw_goal57)                                                    # after mpc61 set it to draw_goal61
        return _m7_main()
    M7.main = m7_main_cov; X.draw_variant = cov_draw_variant(X.draw_variant)
    X.main(); print("COV62_STATS", json.dumps(STATS), flush=True)


if __name__ == "__main__":
    main()
