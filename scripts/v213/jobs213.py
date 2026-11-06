"""Phase 2.13 job lists, rebuilt from files on disk (queue .done files are never trusted): one guarded unit per (arm, seed) running the curriculum
(scripts/v213/run_arm.sh), skipped when every context of that arm/seed is COMPLETE or the unit is active.
  python scripts/v213/jobs213.py play --seeds 1 2 [--arms U S G0 G1 G1s]   -> jobs/p213_play.txt"""
import argparse, json, subprocess
from pathlib import Path

D = json.load(open("results/phase_2_13/DESIGN_213.json")); ap = argparse.ArgumentParser(); ap.add_argument("what", choices=["play", "probe", "mpc", "wm", "vid"]); ap.add_argument("--ctrl", nargs="+", default=["M0", "M1", "M2"]); ap.add_argument("--chunk", type=int, default=3); ap.add_argument("--subset", default=None, help="mpc: only trial ids containing this substring (e.g. _1 for the face-change strata)"); ap.add_argument("--mem", default="4G"); ap.add_argument("--root", default="results/phase_2_13/play", help="play: output root (confirmation runs use results/phase_2_13/conf)"); ap.add_argument("--tag", default=""); ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2]); ap.add_argument("--arms", nargs="+", default=["U", "S", "G0", "G1", "G1s"]); ap.add_argument("--snap", default="s1"); ap.add_argument("--scene-limit", default=None, help="play: per-scene wall cap passed to run_arm.sh (iteration round: 300)"); a = ap.parse_args()
run = subprocess.run(["systemctl", "--user", "list-units", "bdex-p213*", "--no-legend", "--plain"], capture_output=True, text=True).stdout; L = []
if a.what == "vid":                                                          # final videos (rules in DESIGN_213.json videos); one render at a time
    E = f"env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=results/phase_2_13/snap/{a.snap}/src"; V = "results/phase_2_13/videos"; vids = [
        ("hero_G1_s1", f"hero --arm G1 --seed 1"), ("microscope_G1_s1_A-1-i", f"microscope --arm G1 --seed 1 --ctx A-1-i"), ("pair_A-1-i_s1_sc0", "pair --ctx A-1-i --seed 1 --scene 0"), ("pair_A-3-i_s1_sc0", "pair --ctx A-3-i --seed 1 --scene 0"), ("pair_B-1-ii_s1_sc0", "pair --ctx B-1-ii --seed 1 --scene 0"), ("bridge_s1", "bridge --seed 1")]
    for name, args in vids:
        if not Path(f"{V}/{name}.mp4").exists() and not Path(f"{V}/{name}.mp4.json").exists() and f"p213v_{name}" not in run:
            L.append(f"p213v_{name} 4G -- {E} python results/phase_2_13/snap/{a.snap}/scripts/v213/video213.py {args} --out {V}/{name}.mp4")
    f = Path("jobs/p213_vid.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs"); raise SystemExit
if a.what == "wm":                                                           # H4 / E5: two fine-tunes of c5w with identical settings on U vs G1 play (seeds 1-2), then free-running error on seed-3 sessions of every arm
    E = f"env OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json OPLAY_DEVICE=cpu PYTHONPATH=results/phase_2_13/snap/{a.snap}/src"
    for arm in ("U", "G1"):
        out = Path(f"results/phase_2_13/wm/{arm}")
        if not (out / "ensemble.pt").exists() and f"p213w_{arm}" not in run:
            L.append(f"p213w_{arm} 6G -- {E} python -m opportunistic_play.models.train28 --roots results/phase_2_13/wmdata/{arm}_s1 results/phase_2_13/wmdata/{arm}_s2 --out {out} --steps 600 --init results/oplay210/wm/c5w --lr 2e-4 --n-fix 1 --seed 0")
    roots = " ".join(f"results/phase_2_13/wmdata/{arm}_s3" for arm in ("U", "S", "G0", "G1", "G1s"))
    if not Path("results/phase_2_13/wm_err/s3.json").exists() and "p213w_err" not in run:
        L.append(f"p213w_err 6G -- bash -c 'until [ -f results/phase_2_13/wm/U/ensemble.pt ] && [ -f results/phase_2_13/wm/G1/ensemble.pt ]; do sleep 60; done; {E} python scripts/v210b/wm_err210b.py --roots {roots} --wm c5w=results/oplay210/wm/c5w U=results/phase_2_13/wm/U G1=results/phase_2_13/wm/G1 --out results/phase_2_13/wm_err/s3.json --max-groups 600 --groups-per-scene 3'")
    f = Path("jobs/p213_wm.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs"); raise SystemExit
if a.what == "mpc":                                                          # H3 trials, rebuilt from records on disk
    M = json.load(open("docs/cross_effector_wm_2_13/MANIFEST_213.json")); ids = [t["id"] for c in M["cells"].values() for t in c["trials"] if a.subset is None or a.subset in t["id"]]
    for ctrl in a.ctrl:
        todo = [i for i in ids if not Path(f"results/phase_2_13/mpc/{ctrl}/{i}.json").exists() and f"p213m_{ctrl}_{i}" not in run]
        for j in range(0, len(todo), a.chunk):
            ch = todo[j:j + a.chunk]; L.append(f"p213m_{ctrl}_{ch[0]} {a.mem} -- env SNAP=results/phase_2_13/snap/{a.snap} OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=results/phase_2_13/snap/{a.snap}/src python results/phase_2_13/snap/{a.snap}/scripts/v213/eval213.py --ctrl {ctrl} --ids {' '.join(ch)}")
    L.sort(key=lambda l: (int(l.split("_")[1][1]) if False else 0))
    f = Path("jobs/p213_mpc.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs"); raise SystemExit
if a.what == "probe":                                                        # oracle probes of finished sessions: anchor + first-step contexts, arms U S G0 G1, seed 1 (DESIGN metrics.oracle)
    for arm in [x for x in a.arms if x != "G1s"]:
        for s in a.seeds:
            for c in D["curriculum"][:7]:
                f = Path(f"results/phase_2_13/play/{arm}/s{s}/{c}/index.json"); name = f"p213p_{arm}_s{s}_{c}"; od = Path(f"results/phase_2_13/probe/{arm}/s{s}/{c}")
                if not (f.exists() and json.loads(f.read_text()).get("status") == "COMPLETE") or name in run:
                    continue
                if od.exists() and len(list(od.glob("*.json"))) >= 6 and all(json.loads(p.read_text()).get("complete") for p in od.glob("*.json")):
                    continue
                L.append(f"{name} 3G -- env SNAP=results/phase_2_13/snap/{a.snap} OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=results/phase_2_13/snap/{a.snap}/src python results/phase_2_13/snap/{a.snap}/scripts/v213/probe213.py --arm {arm} --seed {s} --ctx {c}")
    f = Path("jobs/p213_probe.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs"); raise SystemExit
for s in a.seeds:
    for arm in a.arms:
        out = Path(f"{a.root}/{arm}/s{s}"); done = all((lambda f: f.exists() and json.loads(f.read_text()).get("status") == "COMPLETE")(out / c / "index.json") for c in D["curriculum"]); name = f"p213_{a.tag}{arm}_s{s}"
        if done or name in run:
            continue
        L.append(f"{name} {'4G' if arm in ('S', 'GS') else '3G'} -- env SNAP=results/phase_2_13/snap/{a.snap}{(' SCENE_LIMIT=' + a.scene_limit) if a.scene_limit else ''} results/phase_2_13/snap/{a.snap}/scripts/v213/run_arm.sh {arm} {s} {a.root}")
f = Path("jobs/p213_play.txt"); f.write_text("".join(x + "\n" for x in L)); Path(str(f) + ".done").unlink(missing_ok=True); print(f, len(L), "jobs")
