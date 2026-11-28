"""Phase 3.11 SO(3) grasp bank G311 (CLAUDE_INSTRUCTIONS_311 §5.2): for every loadable library tool, grasp proposals across SO(3) rather than
only the Phase 3.2 transverse (approach perpendicular to the tool axis) and axial (approach along it) families:
  * the Phase 3.2 generator (grasps32.proposals.propose, n = 1600, seed 0) as before, plus
  * OBLIQUE grasps: a transverse grasp at station s with roll r whose approach axis is tilted by beta in {30, 60} deg toward +/- the tool
    axis (g_z = cos beta * (-up_r) + sin beta * (+/- axis)); jaw axis kept perpendicular to the tool axis and the approach;
screened with the Phase 3.2 geometric screens (jaw aperture, pad span along the approach-orthogonal direction, no material in the palm box,
exposure of the family's exposed region, approach not from below) and the start-pose mount check (every tool vertex >= 2 cm above the table
with the TCP at the start pose T_WG_start of CATALOG_35). Selection: up to K = 12 per tool by greedy farthest-point diversity over
(family, tilt, station, roll), seeded by the highest-exposure proposal; quality / diversity values are recorded. A collision-free rigid pose
is not a force-closure guarantee: the main benchmark idealises the attachment as rigid (no slip); this bank only widens the frozen choices.
No outcome of any trial is read. Output docs/cross_effector_wm_3_11/CATALOG_311.json.
  PYTHONPATH=src python scripts/v311/grasps311.py [--k 12]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35")
from catalog35 import prior_of
from opportunistic_play.envs.effectors import ensure_registered
from opportunistic_play.envs.physical_tool import tool_assets
from opportunistic_play.grasps31.geometry import slab
from opportunistic_play.grasps32.proposals import FAMILIES, propose, regions, screen

TILTS = (30.0, 60.0)


def pose_oblique(V, reg, s, roll, beta, sgn, pad_depth=0.012, up_body=np.array([0, 0, 1.0])):
    ax, c = reg["axis"], reg["centroid"]; sb = slab(V, ax, c, s)
    if sb is None:
        return None, "no material at station"
    P = sb["points"]; ctr = sb["center"]; up = up_body - ax * (up_body @ ax); up /= max(np.linalg.norm(up), 1e-9); Rr = R.from_rotvec(ax * roll); zt = Rr.apply(-up)
    g_z = np.cos(np.radians(beta)) * zt + np.sin(np.radians(beta)) * sgn * ax; g_z /= np.linalg.norm(g_z); g_y = np.cross(ax, g_z); g_y /= max(np.linalg.norm(g_y), 1e-9); g_x = np.cross(g_y, g_z)
    width = float(np.ptp((P - ctr) @ g_y)); height = float(np.ptp((P - ctr) @ g_x)); t_TG = ctr + g_z * pad_depth
    T_TG = np.eye(4); T_TG[:3, :3] = np.stack([g_x, g_y, g_z], 1); T_TG[:3, 3] = t_TG
    return np.linalg.inv(T_TG), dict(width=width, height=height, station=float(s), roll=float(roll), depth=0.0, tilt_deg=float(beta * sgn), center=ctr.tolist())


def mount_ok(V, T_GT, T_WG0, clear=0.02):
    W = (T_WG0[:3, :3] @ (T_GT[:3, :3] @ V.T + T_GT[:3, 3:4])).T + T_WG0[:3, 3]; return bool(W[:, 2].min() >= clear), float(W[:, 2].min())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--k", type=int, default=12); ap.add_argument("--n", type=int, default=1600); a = ap.parse_args()
    inv = json.loads(Path("docs/cross_effector_wm_3_11/INVENTORY_311.json").read_text()); C35 = json.loads(Path("docs/cross_effector_wm_3_5/CATALOG_35.json").read_text()); T_WG0 = np.asarray(C35["T_WG_start"], float)
    out = dict(kind="grasp_bank", version="G311", created=time.strftime("%Y-%m-%d %H:%M %Z"), rule=__doc__.split("\n\n")[0], tools={}, grasps={}); t0 = time.time()
    for tid, r in sorted(inv["tools"].items()):
        if r["status"] != "ok":
            continue
        asset = r["asset"]; ensure_registered(tid); V = tool_assets(asset, "hull")["V_mesh"]; prior = prior_of(asset); props, reg = propose(V, prior, n=a.n, seed=0); rng = np.random.default_rng(311); L = reg["length"]
        for i in range(a.n // 2):
            fam = ["T-handle", "T-head", "T-mid"][i % 3]; s = rng.uniform(*reg[FAMILIES[fam]["hold"]]); roll = rng.uniform(-np.pi, np.pi); beta = TILTS[i % len(TILTS)]; sgn = 1.0 if (i // 3) % 2 == 0 else -1.0
            T, info = pose_oblique(V, reg, s, roll, beta, sgn)
            if T is None:
                continue
            ok, reasons, ex = screen(V, T, info, reg, fam)
            props.append(dict(family=fam + "-oblique", base_family=fam, affordance=FAMILIES[fam]["affordance"], station=float(s), station_frac=float((s - reg["lo"]) / max(L, 1e-9)), roll=float(roll), tilt_deg=info["tilt_deg"], depth=0.0, width=info["width"], height=info["height"], T_GT=T.tolist(), ok=ok, reasons=reasons, exposed=ex))
        feas = []
        for p in props:
            if not p.get("ok"):
                continue
            mo, zmin = mount_ok(V, np.asarray(p["T_GT"], float), T_WG0)
            if mo:
                p["mount_zmin_m"] = round(zmin, 4); p.setdefault("tilt_deg", 0.0); feas.append(p)
        def dist(x, y):
            dr = abs((np.degrees(x["roll"]) - np.degrees(y["roll"]) + 180) % 360 - 180) / 180.0
            return float(x["family"] != y["family"]) + abs(x["station_frac"] - y["station_frac"]) + dr + abs(x["tilt_deg"] - y["tilt_deg"]) / 60.0
        q = lambda p: float(np.mean(list(p["exposed"].values()))) if p.get("exposed") else 0.0; sel = []
        if feas:
            sel.append(max(feas, key=q))
            while len(sel) < min(a.k, len(feas)):
                sel.append(max([p for p in feas if p not in sel], key=lambda p: min(dist(p, s_) for s_ in sel) + 0.25 * q(p)))
        ids = []
        for j, p in enumerate(sel):
            gid = f"{asset}:s{j}"; ids.append(gid); out["grasps"][gid] = dict(id=gid, tool=tid, k=j, family=p["family"], affordance=p.get("affordance"), station_frac=round(p["station_frac"], 4), roll_deg=round(float(np.degrees(p["roll"])), 1), tilt_deg=round(float(p["tilt_deg"]), 1), width=p["width"], exposed=p["exposed"], T_GT=p["T_GT"], mount_zmin_m=p["mount_zmin_m"], quality=round(q(p), 3), bank="G311")
        out["tools"][tid] = dict(n_proposed=len(props), n_feasible=len(feas), n_oblique_feasible=sum("oblique" in p["family"] for p in feas), grasp_ids=ids, families=sorted({out["grasps"][g]["family"] for g in ids}))
        print(tid, "feasible", len(feas), "oblique", out["tools"][tid]["n_oblique_feasible"], "selected", len(ids), out["tools"][tid]["families"], flush=True)
    out["counts"] = dict(tools=len(out["tools"]), grasps=len(out["grasps"]), tools_ge8=sum(len(v["grasp_ids"]) >= 8 for v in out["tools"].values()), oblique_selected=sum("oblique" in g["family"] for g in out["grasps"].values()), seconds=round(time.time() - t0, 1))
    out["sha256"] = hashlib.sha256(json.dumps(dict(out, sha256=None), sort_keys=True).encode()).hexdigest()
    p = Path("docs/cross_effector_wm_3_11/CATALOG_311.json"); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p); print(out["counts"])


if __name__ == "__main__":
    main()
