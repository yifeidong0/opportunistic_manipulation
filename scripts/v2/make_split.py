"""Benchmark v2: 25 training and 10 untouched test targets, frozen before any v2 play or tuning, from ASSET_AUDIT.json. Statistics only, no success data.
  near-duplicates   within 12 % on all extents and 0.1 on fill: one kept, by seeded order
  exposed           objects evaluated as unseen in the first half of Phase 2.8 become `dev_exposed`: never trained on, never counted as unseen, used for model selection
  test              only objects never used as a target in any earlier phase. Geometry strata from k-means on shape statistics; the smallest stratum with at least 2 untouched objects is held out of training entirely (unseen family); the other test objects are drawn in proportion to the strata
  train             earlier training objects that stay eligible, then farthest-point diversity among the rest, boxes at most 40 %
  starts            26 per object: index = 2 * tool index + start number, so each tool sees its own starts; indices 16-25 are the reserve for invalid starts
Writes docs/cross_object_2_8b/SPLIT_V2.json and SPLIT_V2_MANIFEST.json; hard-fails on any violation.  python scripts/v2/make_split.py"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, trimesh
from scipy.cluster.vq import kmeans2
from scipy.spatial.transform import Rotation as R
sys.path.insert(0, "scripts"); sys.path.insert(0, "src")
import p28_freeze as FZ
from opportunistic_play.objects import GSO_MODELS, YCB_MODELS
SEED = 2828; A = json.load(open("docs/cross_object_2_8b/ASSET_AUDIT.json")); S = json.load(open("docs/cross_object_2_8/SPLIT.json")); el = [r for r in A.values() if r["eligible"]]
OLD27 = {"065-g_cups", "050_medium_clamp", "073-c_lego_duplo", "025_mug", "016_pear", "008_pudding_box", "005_tomato_soup_can", "040_large_marker", "009_gelatin_box", "072-c_toy_airplane"}
used = set(S["train"]) | set(S["test"]) | OLD27; exposed = sorted(set(S["test"]) & {r["asset"] for r in el}); rng = np.random.default_rng(SEED); order = rng.permutation(len(el)); keep = []; dup = {}
legacy = [r for r in el if r["asset"] in S["train"]]; rest = [el[i] for i in order if el[i]["asset"] not in S["train"] and el[i]["asset"] not in exposed]
for r in legacy + rest:
    d = [k for k in keep if FZ.near_dup(r, k, tol=0.12)]
    if d:
        dup[r["asset"]] = d[0]["asset"]
    else:
        keep.append(r)
F = np.stack([FZ.feat(r) for r in keep]); mu = F.mean(0); sd = F.std(0) + 1e-9; Z = (F - mu) / sd; K = 6; np.random.seed(SEED); cen, lab = kmeans2(Z, K, seed=SEED, minit="++"); names = [r["asset"] for r in keep]; L = {n: int(l) for n, l in zip(names, lab)}
free = [i for i, n in enumerate(names) if n not in used]; cnt = {k: sum(lab[i] == k for i in free) for k in range(K)}; held = min((k for k in range(K) if cnt[k] >= 2), key=lambda k: (int((lab == k).sum()), k)); test = []
Hi = [i for i in free if lab[i] == held]; rng.shuffle(Hi); test += Hi[:2]; rem = [i for i in free if lab[i] != held]; quota = {k: cnt[k] for k in range(K) if k != held}; tot = sum(quota.values()); take = {k: int(round(8 * v / tot)) for k, v in quota.items()}
while sum(take.values()) > 8: take[max(take, key=take.get)] -= 1
while sum(take.values()) < 8: take[max(quota, key=lambda k: quota[k] / (take[k] + 1))] += 1
for k, q in take.items():
    idx = [i for i in rem if lab[i] == k]; rng.shuffle(idx); test += idx[:q]
assert len(test) == 10, len(test)
tr = [i for i, n in enumerate(names) if n in S["train"]]; pool = [i for i in range(len(names)) if i not in test and i not in tr and lab[i] != held]; box = lambda i: keep[i]["family"] == "box"
while len(tr) < 25:
    d = np.min(np.linalg.norm(Z[pool][:, None] - Z[tr][None], axis=2), axis=1); o = np.argsort(-d)
    for j in o:
        if not box(pool[j]) or sum(box(i) for i in tr) < 10:
            tr.append(pool[j]); pool.pop(int(j)); break
    else:
        raise SystemExit("not enough objects")
train = [names[i] for i in tr]; tst = [names[i] for i in test]
def build(asset, r, seed):
    """Frozen start and goal table of one object, same recipe as Phase 2.8 with 26 starts."""
    d = (YCB_MODELS if (YCB_MODELS / asset).exists() else GSO_MODELS) / asset; hull = trimesh.load(d / "collision.ply", force="mesh").convex_hull; com = np.asarray(hull.center_mass, float); V = np.asarray(hull.vertices, float); g = np.random.default_rng(seed); P = r["poses"]; vy = r["valid_yaw"]; vp = r["valid_pairs"]; yp = sorted(vy, key=lambda i: -P[i]["prob"]); w = np.array([P[p["i"]]["prob"] * P[p["j"]]["prob"] for p in vp], float); w /= w.sum(); out = []
    pidx = g.permutation(np.repeat(np.arange(len(vp)), np.maximum(1, np.round(w * 60).astype(int))))
    for k in range(26):
        i = yp[k % len(yp)]; y = float(g.uniform(-180, 180)); gap = float(g.uniform(0.025, 0.08)); xo = float(g.uniform(-0.025, 0.025)); Rs = R.from_euler("z", y, degrees=True) * R.from_quat(P[i]["q_xyzw"]); xy = FZ.place(com, Rs, V, gap, xo)
        out.append(dict(k=k, goal="yaw90", pose=i, yaw_deg=y, origin_xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=[0, 0, float(np.radians(90.0 * (1 if k % 2 == 0 else -1)))])); out.append(dict(k=k, goal="yaw180", pose=i, yaw_deg=y, origin_xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rotvec_goal_w=[0, 0, float(np.pi)]))
        pr = vp[int(pidx[k % len(pidx)])]; i2 = pr["i"]; Rs2 = R.from_euler("z", y, degrees=True) * R.from_quat(P[i2]["q_xyzw"]); Rq = R.from_euler("z", y, degrees=True) * R.from_rotvec(pr["rotvec_w"]) * R.from_euler("z", -y, degrees=True)
        out.append(dict(k=k, goal="reorient", pose=i2, target_pose=pr["j"], tilt_deg=pr["tilt_deg"], rise_m=pr["rise_m"], yaw_deg=y, origin_xy=FZ.place(com, Rs2, V, gap, xo), q_start_xyzw=Rs2.as_quat().tolist(), rotvec_goal_w=Rq.as_rotvec().tolist()))
    return out
objs = {}
for j, n in enumerate(train + tst + exposed):
    r = A[n]; objs[n] = dict({k: r[k] for k in ("source", "license", "family", "extents", "mass", "sphericity", "fill", "flat_frac", "axis_index", "roll_share", "poses", "valid_yaw", "valid_pairs", "settle")}, stratum=L.get(n), trials=build(n, r, SEED + 10 + j))
Ztr = Z[tr]; nn = np.min(np.linalg.norm(Ztr[:, None] - Ztr[None] + np.eye(len(tr))[..., None] * 1e9, axis=2), axis=1); cut = float(np.percentile(nn, 90)); kind = {}
for i in test:
    d = float(np.min(np.linalg.norm(Ztr - Z[i], axis=1))); kind[names[i]] = "out-of-support geometry" if d > cut else ("unseen family" if lab[i] == held else "unseen instance")
out = dict(version="v2", frozen="2026-11-01", seed=SEED, tools=S["tools"], train=train, test=tst, dev_exposed=exposed, test_kind=kind, held_out_stratum=held, near_duplicates=dup, step=S["step"], objects=objs, trial_rule="start index = 2 * tool index + start number; reserve 16-25", reserve_from=16)
p = Path("docs/cross_object_2_8b/SPLIT_V2.json"); p.write_text(json.dumps(out, indent=0))
sha = hashlib.sha256(p.read_bytes()).hexdigest(); ck = {}
for n in train + tst + exposed:
    d = (YCB_MODELS if (YCB_MODELS / n).exists() else GSO_MODELS) / n; ck[n] = hashlib.sha256((d / "collision.ply").read_bytes()).hexdigest()
Path("docs/cross_object_2_8b/SPLIT_V2_MANIFEST.json").write_text(json.dumps(dict(split_sha256=sha, collision_sha256=ck, counts=dict(train=len(train), test=len(tst), dev_exposed=len(exposed)), strata={n: L.get(n) for n in train + tst + exposed}), indent=1)); print("train", train); print("test", tst, kind); print("exposed", exposed); print("strata train", np.bincount(lab[tr], minlength=K), "test", np.bincount(lab[test], minlength=K), "held", held); print("boxes in train", sum(box(i) for i in tr))
