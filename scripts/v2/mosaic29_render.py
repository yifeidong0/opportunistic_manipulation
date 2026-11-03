"""Render the Phase 2.9 3x3 mosaic from the rendered re-runs selected by mosaic29_select.py. Per panel: walk the selection in order, keep a re-run only if it reproduces the counted outcome and action count, take 15 successes then 5 failures; a panel short of its quota stays short and is reported. Status on screen = the re-run's measured outcome.
  python scripts/v2/mosaic29_render.py [panel indices]   -> results/oplay29/clips/mosaic/{panel_i.mp4, web/panel_i.mp4, mosaic_1080.mp4, manifest.json}"""
import json, os, subprocess, sys
from pathlib import Path
from opportunistic_play.reporting.mosaic import combine, render_panel
FORCES = "--forces" in sys.argv; args = [x for x in sys.argv[1:] if x != "--forces"]; TAG = "_force" if FORCES else ""
from opportunistic_play.envs.cube_scene import DEFAULT_CAM
PANELS = json.load(open("docs/cross_effector_wm_2_9/PANELS.json"))["cells"]
def cam_of(c):
    """Camera of the re-run: the default view on the step scene, aimed at the start position in fixture scenes (as planning/eval29.py sets it)."""
    if c.get("src") == "A":
        return DEFAULT_CAM
    tr = [x for x in PANELS[c["cell"]]["trials"] if x["k"] == c["k"] and x["goal"] == c["goal"]][0]; x, y = tr["origin_xy"]; return ([x + 0.24, y - 0.42, 0.34], [x, y, 0.03])
SEL = json.load(open("docs/cross_effector_wm_2_9/MOSAIC_SELECTION.json")); O = Path("results/oplay29/clips/mosaic"); (O / "web").mkdir(parents=True, exist_ok=True); only = [int(x) for x in args]; M = []
for i, p in enumerate(SEL):
    clips = []; miss = []; ok_n = fail_n = 0
    for c in p["clips"]:
        f = Path(c["rerun"]) / "eval.json"
        if not f.exists():
            miss.append(dict(seed_id=c["seed_id"], why="no re-run")); continue
        T = [t for t in json.load(open(f))["trials"] if t["k"] == c["k"] and t["goal"] == c["goal"]]
        if not T or not T[0].get("video"):
            miss.append(dict(seed_id=c["seed_id"], why="no video")); continue
        t = T[0]
        if bool(t["success30"]) != c["ok"] or t["n_actions"] != c["n_actions"]:
            miss.append(dict(seed_id=c["seed_id"], why=f"not reproduced: counted {c['ok']}/{c['n_actions']}, re-run {t['success30']}/{t['n_actions']}")); continue
        if c["ok"] and ok_n < 15:
            ok_n += 1
        elif not c["ok"] and fail_n < 5:
            fail_n += 1
        else:
            continue
        clips.append(dict(file=str(f), trial=t["trial"], obj=c["obj"], tool=c["tool"], goal=c["goal"], ok=bool(t["success30"]), kind=p["label"], seed_id=c["seed_id"], video=t["video"], cam=cam_of(c)))
    clips = [c for c in clips if c["ok"]] + [c for c in clips if not c["ok"]]
    panel = dict(name=p["name"], kind=f"Phase 2.9 · {p['label']}", clips=clips, short=20 - len(clips), env_label="fixture on object"); info = dict(panel=i, name=p["name"], successes=ok_n, failures=fail_n, short=20 - len(clips), not_used=miss, clips=[dict(seed_id=c["seed_id"], obj=c["obj"], tool=c["tool"], goal=c["goal"], ok=c["ok"]) for c in clips])
    if only and i not in only:
        M.append(info); continue
    f = O / f"panel{TAG}_{i}.mp4"; w = O / "web" / f"panel{TAG}_{i}.mp4"
    if f.exists() and w.exists() and not only:                              # already rendered by an earlier per-panel call
        M.append(info); continue
    t_ = str(f) + ".tmp.mp4"; render_panel(panel, t_, forces=(DEFAULT_CAM if FORCES else None)); os.replace(t_, f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-vf", "scale=960:540", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "30", "-preset", "veryfast", str(w)], check=True); M.append(info); print(i, p["name"], ok_n, fail_n, len(miss), flush=True)
if not FORCES: json.dump(dict(warning="Curated qualitative examples, 15 successes then 5 failures per panel; not an estimate of success rate", fps=15, clip_seconds=6, separator_s=0.4, panels=M), open(O / "manifest.json", "w"), indent=1)
P = [O / f"panel{TAG}_{i}.mp4" for i in range(9)]
if all(x.exists() for x in P) and not only:
    combine(P, O / f"mosaic{TAG}_4k.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(O / f"mosaic{TAG}_4k.mp4"), "-vf", "scale=1920:1080", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "25", "-preset", "medium", str(O / f"mosaic{TAG}_1080.mp4")], check=True); print("mosaic done")
