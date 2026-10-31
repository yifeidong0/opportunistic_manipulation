"""Phase 2.8 frozen benchmark, part 2: near-duplicates, 20 objects, 15/5 split, per-object start and goal tables. Physics settling screen in the
real scene decides pose validity and object validity BEFORE any play or evaluation. Writes docs/cross_object_2_8/SPLIT.json (frozen: never edit by hand).
Deterministic, statistics only. Run:  python scripts/p28_freeze.py"""
import json, sys, collections
from pathlib import Path
import numpy as np, torch
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "src")
SEED = 28
TOOLS = ["013_apple", "004_sugar_box", "040_large_marker", "030_fork", "007_tuna_fish_can", "031_spoon", "050_medium_clamp", "043_phillips_screwdriver"]
STEP = dict(center=[-0.10, 0.11, 0.0075], half=[0.08, 0.03, 0.0075])
GAPS = [0.05, 0.03, 0.07, 0.04, 0.06, 0.025, 0.08, 0.035, 0.055, 0.065]
YAWS = [12.0, -33.0, 58.0, -77.0, 101.0, -140.0, 166.0, 41.0, -8.0, 125.0]
XOFF = [0.01, -0.02, 0.015, -0.015, 0.0, 0.02, -0.025, 0.01, -0.01, 0.025]


def feat(r):
    e = np.array(r["extents"]); return np.array([*np.log(e / 0.08), 2 * r["fill"], 2 * r["sphericity"], 0.5 * np.log(r["mass"] / 0.1), 1.5 * r["flat_frac"]])


def near_dup(a, b, tol=0.12):
    ea, eb = np.array(a["extents"]), np.array(b["extents"])
    return bool(np.all(np.abs(ea - eb) / np.maximum(ea, eb) < tol) and abs(a["fill"] - b["fill"]) < 0.1)


def place(obj_com_b, Rs, V, gap, xoff):
    """Origin xy such that the footprint clears the step by `gap` on its -y side, COM x near the step centre + xoff."""
    Wv = Rs.apply(V); com = Rs.apply(obj_com_b); ymax = Wv[:, 1].max() - com[1]
    cy = STEP["center"][1] - STEP["half"][1] - gap - ymax; cx = STEP["center"][0] + xoff
    return [float(cx - com[0]), float(cy - com[1])]


def build_trials(asset, r, hull, valid_yaw, valid_pairs, rng):
    """10 start indices; yaw goals use yaw-valid poses, the reorientation goal uses (start pose, target pose) from the valid pairs."""
    P = r["poses"]; com_b = np.asarray(hull.center_mass, float); V = np.asarray(hull.vertices, float); out = []
    yp = sorted(valid_yaw, key=lambda i: -P[i]["prob"]); w = np.array([P[p["i"]]["prob"] * P[p["j"]]["prob"] for p in valid_pairs], float); w /= w.sum()
    pair_idx = rng.permutation(np.repeat(np.arange(len(valid_pairs)), np.maximum(1, np.round(w * 40).astype(int))))
    for k in range(10):
        i = yp[k % len(yp)]; Rs = R.from_euler("z", YAWS[k], degrees=True) * R.from_quat(P[i]["q_xyzw"])
        xy = place(com_b, Rs, V, GAPS[k], XOFF[k])
        out.append(dict(k=k, goal="yaw90", pose=i, yaw_deg=YAWS[k], origin_xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=[0, 0, float(np.radians(90.0 * (1 if k % 2 == 0 else -1)))]))
        out.append(dict(k=k, goal="yaw180", pose=i, yaw_deg=YAWS[k], origin_xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=[0, 0, float(np.pi)]))
        pr = valid_pairs[int(pair_idx[k % len(pair_idx)])]; i2 = pr["i"]; Rs2 = R.from_euler("z", YAWS[k], degrees=True) * R.from_quat(P[i2]["q_xyzw"])
        Rq = R.from_euler("z", YAWS[k], degrees=True) * R.from_rotvec(pr["rotvec_w"]) * R.from_euler("z", -YAWS[k], degrees=True)
        out.append(dict(k=k, goal="reorient", pose=i2, target_pose=pr["j"], tilt_deg=pr["tilt_deg"], rise_m=pr["rise_m"], yaw_deg=YAWS[k], origin_xy=place(com_b, Rs2, V, GAPS[k], XOFF[k]), q_start_xyzw=Rs2.as_quat().tolist(), rotvec_goal_w=Rq.as_rotvec().tolist()))
    return out


def settle_screen(asset, r):
    """Every stable pose in the real scene (robot parked): rest within 2 s, moves < 8 deg and < 8 mm. Returns the list of valid pose indices."""
    from opportunistic_play.envs.cube_scene import make_env
    spec = dict(kind="mesh", asset=asset, name=asset, stable=r["poses"])
    env = make_env("ycb:013_apple", step=True, object_spec=spec, step_spec=dict(jitter_y=0.0)); u = env.unwrapped; ok = []; log = []
    import trimesh
    hull = u.obj.hull; com_b = np.asarray(hull.center_mass, float); V = np.asarray(hull.vertices, float)
    for i, p in enumerate(r["poses"]):
        moved = 0.0; rest = True
        for k in (0, 3):
            Rs = R.from_euler("z", YAWS[k], degrees=True) * R.from_quat(p["q_xyzw"]); xy = place(com_b, Rs, V, GAPS[k], XOFF[k]); q = Rs.as_quat(); q = np.array([q[3], q[0], q[1], q[2]])
            u.set_start(np.array([xy[0], xy[1], 0.03]), q, 0.0); env.reset(seed=0); m0 = u.measure()
            for _ in range(20):
                env.step(torch.zeros(1, 7)); m = u.measure()
            ang = float((R.from_quat(m["q"][[1, 2, 3, 0]]) * Rs.inv()).magnitude()); d = float(np.linalg.norm(m["p"][:2] - np.array(xy)))
            rest &= (np.linalg.norm(m["v"]) < 0.01 and np.linalg.norm(m["w"]) < 0.05); moved = max(moved, ang)
            if ang > np.radians(8) or d > 0.008 or not rest:
                rest = False; break
        log.append(dict(i=i, ok=bool(rest), moved_deg=float(np.degrees(moved))))
        if rest:
            ok.append(i)
    env.close()
    return ok, log


def main():
    import trimesh
    from opportunistic_play.envs.effector_library import YCB_MODELS
    E = json.load(open("docs/cross_object_2_8/ELIGIBILITY.json")); el = [r for r in E.values() if r["eligible"]]; el.sort(key=lambda r: -r["volume_cm3"]); keep = []; dropped = []
    for r in el:
        d = [k for k in keep if near_dup(r, k)]
        (dropped if d else keep).append(dict(r, dup_of=d[0]["asset"]) if d else r)
    print(len(el), "eligible,", len(keep), "after near-duplicates:", [r["asset"] for r in keep])
    # physics screen
    screened = []; rejected = {}
    for r in keep:
        ok, log = settle_screen(r["asset"], r); r["settle"] = log
        pairs = [p for p in r["pairs"] if p["i"] in ok and p["j"] in ok]; yaw = [i for i in r["yaw_poses"] if i in ok]
        print(r["asset"], "poses ok", len(ok), "/", len(r["poses"]), "yaw", len(yaw), "pairs", len(pairs), flush=True)
        if yaw and pairs:
            r["valid_yaw"] = yaw; r["valid_pairs"] = pairs; screened.append(r)
        else:
            rejected[r["asset"]] = dict(reason="no settled yaw pose or pair", ok=ok)
    # 20 objects: farthest-point in shape statistics, starting from the object nearest the median
    F = np.stack([feat(r) for r in screened]); sel = [int(np.argmin(np.linalg.norm(F - np.median(F, 0), axis=1)))]
    while len(sel) < min(20, len(screened)):
        d = np.min(np.linalg.norm(F[:, None] - F[sel][None], axis=2), axis=1); d[sel] = -1; sel.append(int(np.argmax(d)))
    chosen = [screened[i] for i in sel]; left = [screened[i]["asset"] for i in range(len(screened)) if i not in sel]
    # shape clusters stay on one side of the split
    n = len(chosen); lab = list(range(n))
    for a in range(n):
        for b in range(a + 1, n):
            if near_dup(chosen[a], chosen[b], tol=0.22):
                la, lb = lab[a], lab[b]; lab = [la if x == lb else x for x in lab]
    rng = np.random.default_rng(SEED); fams = collections.defaultdict(list)
    for i, r in enumerate(chosen):
        fams[r["family"]].append(i)
    quota = {f: max(1, int(round(5 * len(v) / n))) if len(v) >= 3 else 0 for f, v in fams.items()}
    while sum(quota.values()) > 5: quota[max(quota, key=quota.get)] -= 1
    while sum(quota.values()) < 5: quota[max(fams, key=lambda f: len(fams[f]) / (quota[f] + 1))] += 1
    test = []
    for f, q in sorted(quota.items()):
        idx = list(fams[f]); rng.shuffle(idx); got = 0
        for i in idx:
            cl = [j for j in range(n) if lab[j] == lab[i]]
            if got < q and len(cl) == 1 or (got < q and len(cl) <= q - got):
                test += [j for j in cl if j not in test]; got = sum(1 for j in test if chosen[j]["family"] == f)
    test = test[:5]; train = [i for i in range(n) if i not in test]
    rng2 = np.random.default_rng(SEED + 1); objs = {}
    for r in chosen:
        hull = trimesh.load(YCB_MODELS / r["asset"] / "collision.ply", force="mesh").convex_hull
        tr = build_trials(r["asset"], r, hull, r["valid_yaw"], r["valid_pairs"], rng2)
        objs[r["asset"]] = dict(family=r["family"], extents=r["extents"], mass=r["mass"], sphericity=r["sphericity"], fill=r["fill"], flat_frac=r["flat_frac"], poses=r["poses"], valid_yaw=r["valid_yaw"], valid_pairs=r["valid_pairs"], settle=r["settle"], trials=tr)
    out = dict(frozen="2026-10-31", seed=SEED, tools=["ycb:" + t for t in TOOLS], train=[chosen[i]["asset"] for i in train], test=[chosen[i]["asset"] for i in test], objects=objs, not_chosen=left, near_duplicates=[(r["asset"], r["dup_of"]) for r in dropped], rejected_after_physics=rejected,
               step=STEP, rules=dict(eligibility=__import__("scripts_doc", fromlist=["x"]).DOC if False else "see scripts/p28_make_split.py and p28_freeze.py"))
    Path("docs/cross_object_2_8/SPLIT.json").write_text(json.dumps(out, indent=0))
    print("TRAIN", out["train"]); print("TEST", out["test"]); print("families", {a: objs[a]["family"] for a in objs}); print("not chosen", left); print("rejected", rejected)
    print("goal mix: reorientation tilt deg", sorted({round(t['tilt_deg']) for o in objs.values() for t in o['trials'] if t['goal'] == 'reorient'}))


if __name__ == "__main__":
    main()
