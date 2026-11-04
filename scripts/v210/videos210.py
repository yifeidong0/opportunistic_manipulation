"""Phase 2.10 2 x 3 qualitative panel from counted official trials of the frozen controller (exact kinematic replays, render210.py).
Selection rules, declared 2026-11-03 20:15 before any official result existed; per task family (columns: reorientation, reposition, repose), the first
trial in sorted trial-id order of the first rule that has one:
  1. success, at least one fixture, object-fixture contact in >= 5 % of the ticks, any cell with an OOD axis (for reorientation: a flip);
  2. success in a cell with an OOD axis (reorientation: a flip);
  3. any success (reorientation: a flip, then any);
  4. the failure with the smallest best masked error (labelled as a failure).
Top row clean, bottom row force-annotated, same trial. Clips are padded with their last frame to the longest clip.
  python scripts/v210/videos210.py select --ctrl ours   -> docs/cross_effector_wm_2_10/VIDEOS_2x3.json
  python scripts/v210/videos210.py render                -> results/oplay210/clips/2x3/{family}_{clean,force}.mp4 (run inside a guarded unit)
  python scripts/v210/videos210.py assemble              -> results/oplay210/clips/2x3/panel_2x3.mp4"""
import json, subprocess, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v210")
from summary import load  # noqa: E402

import os
TAG = os.environ.get("V210_TAG", "")                                           # test runs on development records use a tag so official outputs are never overwritten
D = Path("docs/cross_effector_wm_2_10"); O = Path(f"results/oplay210/clips/2x3{TAG}"); O.mkdir(parents=True, exist_ok=True); VJ = D / f"VIDEOS_2x3{TAG}.json"
FAM = ("reorientation", "reposition", "repose")


def select(ctrl, man=os.environ.get("V210_MAN", "official")):
    M = json.loads((D / f"MANIFEST_{man}.json").read_text()); cell = {t["id"]: c for c in M["cells"].values() for t in c["trials"]}; R = load("results/oplay210/eval", ctrl, man, light=True); out = {}
    ood = lambda r: cell[r["id"]]["target"] == "test" or cell[r["id"]]["tool"] == "test" or cell[r["id"]]["fixtures"] == "ood"
    fxs = lambda r: float(np.mean([x.get("step") is not None for x in json.loads(Path(f"results/oplay210/eval/{ctrl}/{man}/{r['id']}.json").read_text())["log"]["F"]]))   # force log read on demand (memory)
    for fam in FAM:
        V = sorted([r for r in R.values() if r["family"] == fam and not r["invalid_start"]], key=lambda r: r["id"]); flip = (lambda r: r.get("rot_kind") == "flip") if fam == "reorientation" else (lambda r: True)
        rules = [("success with fixture contact, OOD cell", lambda r: r["success"] and r["n_fix"] > 0 and fxs(r) >= 0.05 and ood(r) and flip(r)), ("success, OOD cell", lambda r: r["success"] and ood(r) and flip(r)), ("success", lambda r: r["success"] and flip(r)), ("success", lambda r: r["success"])]
        pick = None
        for name, f in rules:
            c = [r for r in V if f(r)]
            if c:
                pick = (name, c[0]); break
        if pick is None and V:
            r = min(V, key=lambda r: r["best"]); pick = ("closest failure", r)
        if pick:
            r = pick[1]; out[fam] = dict(id=r["id"], rule=pick[0], success=r["success"], cell=[k for k, c in M["cells"].items() if any(t["id"] == r["id"] for t in c["trials"])][0], asset=r["asset"], tool=r["tool"], n_fix=r["n_fix"], rot_kind=r.get("rot_kind"), rec=f"results/oplay210/eval/{ctrl}/{man}/{r['id']}.json")
    VJ.write_text(json.dumps(dict(ctrl=ctrl, manifest=man, rules="see scripts/v210/videos210.py docstring", picks=out), indent=1)); print(json.dumps(out, indent=1))


def render():
    V = json.loads(VJ.read_text())
    for fam, p in V["picks"].items():
        for st in ("clean", "force"):
            f = O / f"{fam}_{st}.mp4"
            if not f.exists():
                subprocess.run([sys.executable, "scripts/v210/render210.py", "--rec", p["rec"], "--manifest", V["manifest"], "--style", st, "--out", str(f), "--label", "Ours (frozen Phase 2.10)"], check=True)


def assemble():
    V = json.loads(VJ.read_text()); fams = [f for f in FAM if f in V["picks"]]; ins = []
    for st in ("clean", "force"):
        for fam in fams:
            ins += ["-i", str(O / f"{fam}_{st}.mp4")]
    n = len(fams); flt = "".join(f"[{i}:v]scale=900:-2,tpad=stop=-1:stop_mode=clone[v{i}];" for i in range(2 * n))
    flt += "".join(f"[v{i}]" for i in range(n)) + f"hstack=inputs={n}[top];" + "".join(f"[v{n + i}]" for i in range(n)) + f"hstack=inputs={n}[bot];[top][bot]vstack=inputs=2,pad=ceil(iw/2)*2:ceil(ih/2)*2[out]"
    dur = max(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(O / f"{f}_force.mp4")], capture_output=True, text=True).stdout or 0) for f in fams)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", flt, "-map", "[out]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "veryfast", str(O / "panel_2x3.mp4")], check=True); print(O / "panel_2x3.mp4")


if __name__ == "__main__":
    {"select": lambda: select(sys.argv[sys.argv.index("--ctrl") + 1] if "--ctrl" in sys.argv else "ours"), "render": render, "assemble": assemble}[sys.argv[1]]()
