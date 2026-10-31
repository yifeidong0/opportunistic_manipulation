"""Phase 2.7 target-object set: 12 YCB objects beyond the cube, chosen by hull statistics only: largest extent 40-130 mm, at least 2 stable
resting faces (so yaw and flip goals are defined) OR round (yaw goals only), mass <= 1 kg; near-duplicates dropped like the effector split.
Writes configs/oplay/objects_2_7.json with per-object hull stats and the goal classes that are defined for it."""
import json, numpy as np, sys
sys.path.insert(0, "src")
from opportunistic_play.objects import MeshObject
from opportunistic_play.envs.effector_library import ycb_ids, hull_family
rows = {}
for a in ycb_ids():
    try:
        o = MeshObject(a)
    except Exception as ex:
        continue
    ext = np.ptp(np.asarray(o.hull.vertices), 0); big = float(ext.max())
    if not (0.04 <= big <= 0.13) or o.mass > 1.0:
        continue
    fam, spher, aspect, fill = hull_family(o.hull); nf = int(o.n_faces)
    goals = ["yaw90", "yaw180"] + (["flip90"] if nf >= 2 and fam != "round" else [])
    rows[a] = dict(asset=a, extents=sorted(ext.tolist()), mass=o.mass, n_stable_faces=nf, family=fam, sphericity=spher, goals=goals, hull_volume_cm3=float(o.hull.volume * 1e6))
keep = []
for a, r in sorted(rows.items(), key=lambda kv: -kv[1]["hull_volume_cm3"]):
    ext = np.array(r["extents"])
    if any(rows[k]["family"] == r["family"] and np.all(np.abs(np.array(rows[k]["extents"]) - ext) / np.maximum(ext, 1e-3) < 0.08) for k in keep):
        continue
    keep.append(a)
# 12 objects: at most 3 per family, prefer those with flip goals, deterministic
import collections
rng = np.random.default_rng(27); sel = []; per = collections.Counter()
for a in sorted(keep, key=lambda k: (-(len(rows[k]["goals"])), rng.random())):      # flip-capable objects first, at most 3 per family, 2 round (yaw-only) at the end
    cap = 2 if rows[a]["family"] == "round" else 3
    if per[rows[a]["family"]] >= cap or len(sel) >= 12:
        continue
    sel.append(a); per[rows[a]["family"]] += 1
out = dict(objects=[rows[a] for a in sel], candidates=len(keep), rule=__doc__)
json.dump(out, open("configs/oplay/objects_2_7.json", "w"), indent=1)
for a in sel: print(f"{a:26s} {rows[a]['family']:10s} faces {rows[a]['n_stable_faces']:2d} max {max(rows[a]['extents'])*1000:4.0f} mm mass {rows[a]['mass']*1000:4.0f} g goals {rows[a]['goals']}")
print(len(sel), "objects of", len(keep), "candidates")
