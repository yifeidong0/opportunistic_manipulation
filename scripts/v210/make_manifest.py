"""Trial manifests of the Phase 2.10 benchmark from SPLITS_210.json; deterministic; a geometric validity check only (no planner, no result).
  python scripts/v210/make_manifest.py dev       -> docs/cross_effector_wm_2_10/MANIFEST_dev.json  (training targets at reserve starts + development objects, training tools, training recipes)
  python scripts/v210/make_manifest.py official  -> MANIFEST_official.json (target x tool x fixture x family, 40 trials per cell)
Trial: start = an entry of the frozen Phase 2.8 trial table (stable pose and its validated goal rotation), turned by a yaw psi and moved to a new xy;
goal rotation = the entry's world rotation turned by psi, applied to the settled start; position goal = settled COM xy + d. Fixture recipe realised
around the start; every box must clear the object at its start and at its goal pose by 5 mm. A draw that fails is redrawn (next xy, then next recipe), counted.
Benchmark v2 (2026-11-04; `official_v2`, `dev_v2`): clearances are measured between footprint polygons (the v1 vertex test missed thin boxes crossing a
footprint); the goal footprint clears every box by max(4 cm, 0.25 x the object's largest horizontal extent) and the 5 cm success disc around the goal
COM touches no box, so the goal is free table; and the
straight sweep of the footprint from start to goal does not cut into any box (it may slide along one), so a position goal is reachable without passing
through or around a box."""
import hashlib, json, sys
from itertools import product
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import footprint, box_outline, poly_gap, realize
from opportunistic_play.envs.scenes29 import world_hull
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec

D = Path("docs/cross_effector_wm_2_10"); SP = json.loads((D / "SPLITS_210.json").read_text()); TB = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json"))
START = dict(x=(-0.19, -0.02), y=(-0.16, 0.11)); GOAL_COM = dict(x=(-0.30, 0.06), y=(-0.24, 0.24)); FOOT = dict(x=(-0.36, 0.12), y=(-0.30, 0.30))
DIRS = dict(far=0.0, left=90.0, near=180.0, right=-90.0)          # world direction of the displacement (deg about +z); the robot base is at x = -0.56
DIST = dict(reposition=(0.10, 0.18), repose=(0.08, 0.15))
V2 = dict(start_gap=0.005, goal_gap=0.04, goal_gap_ext=0.25, corridor_gap=0.0)    # benchmark v2 clearances (m; goal_gap_ext x largest horizontal extent; corridor: the sweep may touch a box, not cut into it)
_hull = {}


def hull(asset):
    if asset not in _hull:
        o = ObjectModel.from_spec(object_spec(TB, asset)); _hull[asset] = (np.asarray(o.hull.vertices, float), np.asarray(o.hull.center_mass, float))
    return _hull[asset]


def entries(asset, kind, ks):
    goal = dict(yaw90="yaw90", yaw180="yaw180", flip="reorient", none="yaw90")[kind]
    return [t for t in TB["objects"][asset]["trials"] if t["goal"] == goal and t["k"] in ks]


def in_box(xy, B):
    return B["x"][0] <= xy[0] <= B["x"][1] and B["y"][0] <= xy[1] <= B["y"][1]


def v2_check(Vs, Vg, d, family, g_com):
    """Benchmark v2 acceptance of a complete fixture layout (see the module note); returns a reason or None."""
    Fs = footprint(Vs); Fg = footprint(Vg) if Vg is not None else None; ext = float(np.ptp(Fs, axis=0).max())
    sweep = footprint(np.r_[Fs, Fs + d, Fg]) if family in ("reposition", "repose") else None
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False); disc = np.asarray(g_com)[None] + 0.05 * np.stack([np.cos(a), np.sin(a)], 1)   # the 5 cm success disc of the goal COM

    def check(boxes):
        for b in boxes:
            O = box_outline(b)
            if poly_gap(Fs, O) < V2["start_gap"] or (Fg is not None and poly_gap(Fg, O) < V2["start_gap"]):
                return "v2_overlap"
            if sweep is not None and (poly_gap(Fg, O) < max(V2["goal_gap"], V2["goal_gap_ext"] * ext) or poly_gap(disc, O) < 0):
                return "v2_goal_gap"
            if sweep is not None and poly_gap(sweep, O) < V2["corridor_gap"]:
                return "v2_corridor"
        return None
    return check


def make_trial(tid, asset, tool, family, kind, ks, fix_pool, rng, direction=None, v2=False):
    V, com_b = hull(asset); E = entries(asset, kind, ks); rej = dict(goal_region=0, fixture=0)
    for attempt in range(60):
        e = E[int(rng.integers(len(E)))]; psi = float(rng.uniform(-np.pi, np.pi)); Rs = R.from_rotvec([0, 0, psi]) * R.from_quat(e["q_start_xyzw"])
        rv = R.from_rotvec([0, 0, psi]).apply(np.asarray(e["rotvec_goal_w"], float)) if kind != "none" else np.zeros(3); Rg = R.from_rotvec(rv) * Rs
        xy = np.array([rng.uniform(*START["x"]), rng.uniform(*START["y"])]); Vs = world_hull(V, Rs, xy); com0 = Vs.mean(0)[:2] * 0 + (Rs.apply(com_b) + np.r_[xy, 0])[:2]
        d = np.zeros(2); keep = []; Vg = None
        if family in ("reposition", "repose"):
            ang = np.radians(DIRS[direction] + rng.uniform(-25, 25)); r_ = rng.uniform(*DIST[family]); d = r_ * np.array([np.cos(ang), np.sin(ang)])
            Vg = world_hull(V, Rg if family == "repose" else Rs, xy + d)
            if not in_box(com0 + d, GOAL_COM) or Vg[:, 0].min() < FOOT["x"][0] or Vg[:, 0].max() > FOOT["x"][1] or np.abs(Vg[:, 1]).max() > FOOT["y"][1]:
                rej["goal_region"] += 1; continue
            keep = [Vg]
        elif kind != "none":
            keep = [world_hull(V, Rg, xy)]; Vg = keep[0]
        boxes, rot_k, rec_id = None, None, None
        if fix_pool is not None:
            rec = fix_pool[int(rng.integers(len(fix_pool)))]; boxes, rot_k = realize(rec, Vs, keep_clear=keep, check=v2_check(Vs, Vg, d, family, com0 + d) if v2 else None)
            if boxes is None:
                rej["fixture"] += 1
                for w in (rot_k if v2 else []):
                    rej[w] = rej.get(w, 0) + 1
                continue
            rec_id = rec["hash"]
        return dict(id=tid, asset=asset, tool=tool, family=family, rot_kind=(kind if family != "reposition" else None), direction=direction, entry_k=int(e["k"]), pose=int(e["pose"]), psi_deg=float(np.degrees(psi)),
                    origin_xy=[float(x) for x in xy], q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=([float(x) for x in rv] if family != "reposition" else None), d_goal=([float(x) for x in d] if family != "reposition" and family != "repose" and False else ([float(x) for x in d] if family in ("reposition", "repose") else None)),
                    n_fix=0 if boxes is None else len(boxes), recipe=rec_id, layout_turn=rot_k, boxes=boxes, rejected=rej, attempts=attempt + 1)
    raise RuntimeError(f"no valid trial {tid}: {rej}")


def cell_trials(name, assets, tools, family, fix_pool, n, ks, seed, v2=False):
    rng = np.random.default_rng(int(hashlib.sha256(name.encode()).hexdigest(), 16) % 2 ** 32); A = list(assets); T = list(tools); rng.shuffle(A); rng.shuffle(T); out = []
    kinds = ["yaw90", "yaw180", "flip"]; dirs = list(DIRS)
    for i in range(n):
        kind = kinds[i % 3] if family in ("reorientation", "repose") else "none"; direction = dirs[(i // (3 if family == "repose" else 1)) % 4] if family != "reorientation" else None
        pool = fix_pool
        if fix_pool is not None and len({r["n"] for r in fix_pool}) > 1:      # mixed pools alternate single and double layouts, so the counts stay balanced
            pool = [r for r in fix_pool if r["n"] == 1 + i % 2]
        out.append(make_trial(f"{name}_{i:02d}", A[i % len(A)], T[(i * 7 + i // len(A)) % len(T)], family, kind, ks, pool, rng, direction, v2))
    return out


def fix_pool(stratum, which):
    if stratum == "none":
        return None
    F = SP["fixtures"][which]
    return [r for r in F if r["n"] == int(stratum[-1])] if stratum in ("n1", "n2") else F


FAM = ("reorientation", "reposition", "repose")
SHORT = dict(reorientation="rot", reposition="pos", repose="pose")
if __name__ == "__main__":
    what = sys.argv[1]; cells = {}; v2 = what.endswith("_v2"); base = what[:-3] if v2 else what
    if base == "dev":
        A = SP["targets"]["train"]; Ad = SP["targets"]["dev"]
        for fam, fs in product(FAM, ("none", "n1", "n2")):
            name = f"dev_{SHORT[fam]}_{fs}"; tr = cell_trials(name, A, SP["tools"]["train"], fam, fix_pool(fs, "train"), 30, range(16, 26), 0, v2)
            tr += cell_trials(name + "_d", Ad, SP["tools"]["train"], fam, fix_pool(fs, "train"), 10, range(0, 26), 0, v2)
            cells[name] = dict(family=fam, fixtures=fs, target="train+dev", tool="train", trials=tr)
    elif base == "wrench":                                                     # RQ2 downstream panel: the adaptation tool only, training objects at reserve starts + development objects
        A = SP["targets"]["train"] + SP["targets"]["dev"]
        for fam, fs in product(FAM, ("none", "n1", "n2")):
            name = f"wr_{SHORT[fam]}_{fs}"; cells[name] = dict(family=fam, fixtures=fs, target="train+dev", tool="ycb:042_adjustable_wrench", trials=cell_trials(name, A, ["ycb:042_adjustable_wrench"], fam, fix_pool(fs, "train"), 16, range(16, 26), 0, v2))
    else:
        for ts, ls, fs, fam in product(("train", "test"), ("train", "test"), ("none", "id", "ood"), FAM):
            name = f"o_{ts[:2]}{ls[:2]}_{fs}_{SHORT[fam]}"; pool = None if fs == "none" else SP["fixtures"]["val" if fs == "id" else "ood"]
            cells[name] = dict(family=fam, fixtures=fs, target=ts, tool=ls, trials=cell_trials(name, SP["targets"][ts], SP["tools"][ls], fam, pool, 40, range(0, 16), 0, v2))
    body = dict(kind=what, frozen="2026-11-04" if v2 else "2026-11-03", splits_sha=SP["sha256"], cells=cells, n=sum(len(c["trials"]) for c in cells.values()))
    if v2:
        body["v2"] = V2
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest()
    out = D / f"MANIFEST_{what}.json"; tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, default=float)); tmp.replace(out)
    rej = {}
    for c in cells.values():
        for t in c["trials"]:
            for k, v in t["rejected"].items():
                rej[k] = rej.get(k, 0) + v
    print(what, len(cells), "cells", body["n"], "trials, rejected draws", rej, body["sha256"][:12])
