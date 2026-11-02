"""Frozen scene manifest of the Phase 2.9 evaluation, written before any tuning; scene seeds depend only on the panel, object, tool, stratum and start number, never on a result.
Panel B: random fixture scenes, fixture count 0, 1, 2, 3 in equal numbers, objects of test and training, each with 4 tools (test) or 2 tools (training), 2 starts, 3 goals. The stable pose and the relative goal of each trial come from the frozen benchmark table (start number 2 * tool index + s); world yaw and position are new.
Panel C: reserved fixture sizes, angles and start bins, test objects, 2 tools, 1 to 3 fixtures, 1 start, 3 goals.
  python scripts/v2/make_panels29.py"""
import hashlib, json, os
from pathlib import Path
import numpy as np
os.environ.setdefault("OPLAY_SPLIT", "docs/cross_object_2_8b/SPLIT_V3.json")
from scipy.spatial.transform import Rotation as R
from opportunistic_play.envs.scenes29 import load_cfg, sample_scene, start_pose
from opportunistic_play.objects import ObjectModel
from opportunistic_play.planning.eval28 import object_spec
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); cfg = load_cfg(); T = S["tools"]; GOALS = ("yaw90", "yaw180", "reorient"); out = {}; rej = {}
def sd(*k):
    return int(hashlib.sha256(":".join(map(str, k)).encode()).hexdigest(), 16) % (2 ** 31)
def entry(panel, split, o, t, n, s, V, holdout):
    ti = T.index(t); k = 2 * ti + s; seed = sd("panel29", panel, o, t, n, s); rng = np.random.default_rng(seed); e = S["objects"][o]; tr = [x for x in e["trials"] if x["k"] == k and x["goal"] in GOALS]; assert len(tr) == 3, (o, k)
    ip = tr[0]["pose"]; c2 = dict(cfg, max_tries=150)
    for att in range(60):                                                  # a start with no room for this fixture count: next position, same stable pose
        _, _, xy, _ = start_pose(rng, e, cfg, holdout); yaw = float(rng.uniform(-180, 180)); Rs = R.from_euler("z", yaw, degrees=True) * R.from_quat(e["poses"][ip]["q_xyzw"]); dy = yaw - float(tr[0]["yaw_deg"]); Rd = R.from_euler("z", dy, degrees=True); also = [Rd * R.from_quat(x["q_start_xyzw"]) for x in tr]
        try:
            sc = sample_scene(seed + att, V, e, n=n, cfg=c2, holdout=holdout, start=(ip, yaw, xy, Rs), also=also); rej["start_redraws"] = rej.get("start_redraws", 0) + att; break
        except RuntimeError:
            continue
    else:
        raise RuntimeError(f"no scene {o} {n}")
    for k_, v in sc["rejected"].items():
        rej[k_] = rej.get(k_, 0) + v
    trials = []
    for x in tr:
        q0 = R.from_quat(x["q_start_xyzw"]); rv = np.asarray(x["rotvec_goal_w"], float); Rq = Rd * q0; trials.append(dict(k=x["k"], goal=x["goal"], pose=x["pose"], yaw_deg=yaw, origin_xy=xy, q_start_xyzw=Rq.as_quat().tolist(), rotvec_goal_w=Rd.apply(rv).tolist(), target_pose=x.get("target_pose"), tilt_deg=x.get("tilt_deg")))
    return dict(panel=panel, split=split, asset=o, tool=t, n=n, s=s, scene=sc, trials=trials)
for split, n_tools, step in (("test", 4, 2), ("train", 2, 4)):
    for i, o in enumerate(S[split]):
        V = np.asarray(ObjectModel.from_spec(object_spec(S, o)).hull.vertices, float)
        for j in range(n_tools):
            t = T[(i + j * step) % 8]
            for n in range(4):
                for s in (0, 1):
                    k = f"B_{split}_{i:02d}_{j}_{n}_{s}"; out[k] = entry("B", split, o, t, n, s, V, False)
for i, o in enumerate(S["test"]):
    V = np.asarray(ObjectModel.from_spec(object_spec(S, o)).hull.vertices, float)
    for j in range(2):
        t = T[(i + j * 3) % 8]
        for n in (1, 2, 3):
            k = f"C_test_{i:02d}_{j}_{n}_0"; out[k] = entry("C", "test", o, t, n, 0, V, True)
f = Path("docs/cross_effector_wm_2_9/PANELS.json"); txt = json.dumps(dict(version=1, frozen="2026-11-03", config_sha=hashlib.sha256(Path("configs/phase29/scenes.json").read_bytes()).hexdigest(), rejected_draws=rej, cells=out)); tmp = Path(str(f) + ".tmp"); tmp.write_text(txt); tmp.replace(f); print(len(out), "cells", rej, hashlib.sha256(txt.encode()).hexdigest()[:12])
