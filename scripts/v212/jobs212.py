"""Phase 2.12 job lists, rebuilt from files on disk (a finished unit has its output file; queue .done files are never trusted).
  python scripts/v212/jobs212.py e1 --snap S   -> jobs/p212_e1.txt (pools first, then every unfinished (state, role) branch job)
  python scripts/v212/jobs212.py e2 --snap S   -> jobs/p212_e2.txt (unfinished play sessions)
  python scripts/v212/jobs212.py vid --snap S  -> jobs/p212_vid.txt (videos whose records are complete and whose mp4 is missing; run with --parallel 3 --global-prefix p212v)"""
import argparse, json, subprocess
from pathlib import Path
D = json.load(open("results/phase_2_12/DESIGN_212.json")); D["sessions"] = D["sessions"] + sum((json.load(open(f"results/phase_2_12/DESIGN_212_{e}.json"))["sessions"] for e in ("ext1", "ext2") if __import__("os").path.exists(f"results/phase_2_12/DESIGN_212_{e}.json")), []); ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["e1", "e2", "vid"]); ap.add_argument("--snap", required=True); a = ap.parse_args()
E = f"env PYTHONPATH=results/phase_2_12/snap/{a.snap}/src OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json"; run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p212_*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; L = []
if a.what == "e1":
    E1 = Path("results/phase_2_12/e1"); need = [s["sid"] for s in D["states"] if not (E1 / s["sid"] / "pool.json").exists()]
    if need and "p212_e1_pools" not in run:
        L.append(f"p212_e1_pools 3G -- {E} python scripts/v212/e1_run212.py --role pool --sid {' '.join(need)}")
    for role in ("B", "S"):
        for s in D["states"]:
            f = E1 / s["sid"] / f"branches_{role}.json"
            if (f.exists() and json.loads(f.read_text()).get("complete")) or f"p212_e1_{role}_{s['sid']}" in run:
                continue
            L.append(f"p212_e1_{role}_{s['sid']} 3G -- {E} python scripts/v212/e1_run212.py --role {role} --sid {s['sid']}")
elif a.what == "vid":
    V = Path("results/phase_2_12/videos"); ok = lambda f: f.exists() and json.loads(f.read_text()).get("complete")
    for tool in sorted({x["tool"] for x in D["sessions"]}):
        for scene in sorted({x["scene"] for x in D["sessions"]}):
            done = all((lambda f: f.exists() and json.loads(f.read_text())["ticks"] >= 4000)(Path(f"results/phase_2_12/e2/{arm}/{tool.split(':')[1]}/{scene}/s1/ds/index.json")) for arm in "ADEF")
            name = f"p212v_e2_{tool.split('_')[1]}_{scene}"; out = V / f"e2_{tool.split('_')[1]}_{scene}_s1.mp4"
            if done and not out.exists() and name not in run:
                L.append(f"{name} 4G -- {E} python scripts/v212/video212.py e2 --tool {tool} --scene {scene} --seed 1 --out {out}")
    for s in D["states"]:
        e = Path("results/phase_2_12/e1") / s["sid"]; name = f"p212v_e1_{s['sid']}"; out = V / f"e1_{s['sid']}.mp4"
        if ok(e / "branches_B.json") and ok(e / "branches_S.json") and not out.exists() and name not in run:
            L.append(f"{name} 4G -- {E} python scripts/v212/video212.py e1 --sid {s['sid']} --out {out}")
else:
    for x in D["sessions"]:
        tag = x.get("tag", x["arm"]); out = Path(f"results/phase_2_12/e2/{tag}/{x['tool'].split(':')[1]}/{x['scene']}/s{x['seed']}/ds"); name = f"p212_e2_{tag}_{x['tool'].split('_')[1]}_{x['scene']}_s{x['seed']}"
        f = out / "index.json"
        if (f.exists() and json.loads(f.read_text())["ticks"] >= x["budget"]) or name in run:
            continue
        L.append(f"{name} 3G -- {E} python scripts/v212/e2_play212.py --arm {x['arm']} --tool {x['tool']} --asset {x['asset']} --scene {x['scene']} --seed {x['seed']} --budget {x['budget']} --out {out}" + (" --freeze-atlas" if x.get("freeze_atlas") else ""))
f = Path(f"jobs/p212_{a.what}.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs")
