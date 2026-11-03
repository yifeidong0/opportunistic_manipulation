"""3x3 qualitative mosaic of the frozen Phase 2.9 controller: six training panels and three test panels, 15 successes then 5 failures each, chosen from counted locked trials by the deterministic diversity rule of reporting/mosaic.select, with spares. Every chosen trial is re-run alone with rendering; a clip enters the mosaic only if its re-run reproduces the counted outcome and action count, and its status is the re-run's measured outcome.
  python scripts/v2/mosaic29_select.py   -> docs/cross_effector_wm_2_9/MOSAIC_SELECTION.json, jobs/p29_mosaic.txt"""
import glob, json
from pathlib import Path
from opportunistic_play.reporting.mosaic import select
P = json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"]; F = json.load(open("docs/cross_effector_wm_2_9/FROZEN_29.json")); SP = "docs/cross_object_2_8b/SPLIT_V3.json"
pool = []
for f in sorted(glob.glob("results/oplay29/final/A/ours29/*/*/*/eval.json")):
    split, o, e = f.split("/")[-4:-1]
    for t in json.load(open(f))["trials"]:
        if not t["invalid_start"]:
            g = "A_" + split + ("_reorient" if t["goal"] == "reorient" else "_yaw")
            pool.append(dict(src="A", file=f, kind=g, obj=o, tool=e, goal=t["goal"], ok=bool(t["success30"]), k=t["k"], n_actions=t["n_actions"], seed_id=f"{g}/{o}/{e}/{t['goal']}/{t['k']}"))
for f in sorted(glob.glob("results/oplay29/final/[BC]/ours29/*/eval.json")):
    cell = f.split("/")[-2]; c = P[cell]
    for t in json.load(open(f))["trials"]:
        if not t["invalid_start"]:
            n = c["n"]; g = f"B_{c['split']}_{n}" if c["panel"] == "B" else "C_test"
            pool.append(dict(src="B", cell=cell, file=f, kind=g, obj=c["asset"], tool=c["tool"].split(":")[1], goal=t["goal"], ok=bool(t["success30"]), k=t["k"], n_actions=t["n_actions"], seed_id=f"{cell}/{t['goal']}/{t['k']}"))
PN = [dict(name="Training objects, Phase 2.8 step, yaw goals", kind="A_train_yaw", label="TRAIN · STEP"), dict(name="Training objects, Phase 2.8 step, reorient goals", kind="A_train_reorient", label="TRAIN · STEP"),
      dict(name="Training objects, no fixture", kind="B_train_0", label="TRAIN · 0 FIXTURES"), dict(name="Training objects, 1 random fixture", kind="B_train_1", label="TRAIN · 1 FIXTURE"),
      dict(name="Training objects, 2 random fixtures", kind="B_train_2", label="TRAIN · 2 FIXTURES"), dict(name="Training objects, 3 random fixtures", kind="B_train_3", label="TRAIN · 3 FIXTURES"),
      dict(name="Test objects, Phase 2.8 step", kind="A_test", label="TEST · STEP"), dict(name="Test objects, 0-1 random fixtures", kind="B_test_01", label="TEST · 0-1 FIXTURES"), dict(name="Test objects, 2-3 fixtures and reserved fixture sizes", kind="B_test_23C", label="TEST · 2-3 FIXTURES")]
for x in pool:                                                             # merge groups for the test panels
    if x["kind"].startswith("A_test"):
        x["kind"] = "A_test"
    elif x["kind"] in ("B_test_0", "B_test_1"):
        x["kind"] = "B_test_01"
    elif x["kind"] in ("B_test_2", "B_test_3", "C_test"):
        x["kind"] = "B_test_23C"
SEL = select(pool, PN, per=(19, 7)); L = []; Fj = json.dumps(F["planner"])
for i, p in enumerate(SEL):
    for j, c in enumerate(p["clips"]):
        out = f"results/oplay29/clips/mosaic/runs/p{i}_{j:02d}"; c["rerun"] = out
        if c["src"] == "A":
            L.append(f"p29m_{i}_{j:02d} 4G -- env OPLAY_SPLIT={SP} python -m opportunistic_play.planning.eval28 --asset {c['obj']} --tool ycb:{c['tool']} --policy pom --starts {c['k']} --goals {c['goal']} --planner-json '{Fj}' --checkpoint {F['checkpoint']} --pom {F['om']} --video-every 1 --out {out}")
        else:
            L.append(f"p29m_{i}_{j:02d} 4G -- env OPLAY_SPLIT={SP} python -m opportunistic_play.planning.eval29 --cell {c['cell']} --only {c['k']} {c['goal']} --policy pom --planner-json '{Fj}' --checkpoint {F['checkpoint']} --pom {F['om']} --video-every 1 --out {out}")
    print(i, p["name"], len(p["clips"]), sum(c["ok"] for c in p["clips"]), "short", p["short"])
json.dump(SEL, open("docs/cross_effector_wm_2_9/MOSAIC_SELECTION.json", "w"), indent=1); open("jobs/p29_mosaic.txt", "w").write("\n".join(L) + "\n"); print(len(L), "re-runs")
