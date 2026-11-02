"""3 x 3 mosaic from the locked evaluation of benchmark v2: six training panels and three test panels, each anchored to a geometry group, 15 successes then 5 failures, 0.4 s full-panel white between episodes. Selection rule in reporting/mosaic.select: deterministic, diversity first, success flags never changed.
Writes results/oplay28c/mosaic/: panel_<i>.mp4 (1280 x 720), web/panel_<i>.mp4, mosaic_4k.mp4, mosaic_1080.mp4, qualitative_manifest.json, stills. A panel short of its quota stays short and is reported.  python scripts/v2/make_mosaic.py [--run ours] [--panels 0 1 ...]"""
import argparse, hashlib, json, subprocess
from pathlib import Path
import imageio, numpy as np
from PIL import Image
from opportunistic_play.reporting.mosaic import CLIP_S, FPS, WHITE_F, combine, eligible, render_panel, select
ap = argparse.ArgumentParser(); ap.add_argument("--run", default="ours"); ap.add_argument("--out", default="results/oplay28c/mosaic"); ap.add_argument("--panels", type=int, nargs="*"); a = ap.parse_args(); O = Path(a.out); (O / "web").mkdir(parents=True, exist_ok=True); (O / "stills").mkdir(exist_ok=True)
S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); st = lambda L, q: [n for n in L if S["objects"][n]["stratum"] in q]
P = eligible(f"results/oplay28c/final/{a.run}/train", "train") + eligible(f"results/oplay28c/final/{a.run}/test", "test")
PN = [dict(name="large irregular", kind="train", objects=st(S["train"], [0])), dict(name="small irregular", kind="train", objects=st(S["train"], [1])), dict(name="small blocks and bricks", kind="train", objects=st(S["train"], [2])), dict(name="flat packages and housings", kind="train", objects=st(S["train"], [3])), dict(name="boxes", kind="train", objects=st(S["train"], [5])), dict(name="all training objects", kind="train", objects=None), dict(name="boxes and blocks", kind="test", objects=[n for n in S["test"] if S["objects"][n]["family"] == "box"]), dict(name="irregular", kind="test", objects=[n for n in S["test"] if S["objects"][n]["family"] != "box"]), dict(name="all test objects", kind="test", objects=None)]
SEL = select(P, PN); M = []; files = []
for i, p in enumerate(SEL):
    f = O / f"panel_{i}.mp4"; w = O / "web" / f"panel_{i}.mp4"
    if a.panels and i not in a.panels:
        continue
    r = render_panel(p, str(f)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-vf", "scale=960:540", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "30", "-preset", "veryfast", str(w)], check=True); r["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest(); r["web_mb"] = round(w.stat().st_size / 1e6, 1); M.append(r); files.append(f); print(p["name"], p["kind"], len(p["clips"]), "clips, short", p["short"], r["web_mb"], "MB", flush=True)
    rd = imageio.get_reader(f); n_ok = sum(c["ok"] for c in r["clips"]); idx = {"first success": r["clips"][0]["start_frame"] + 40, "failure": (r["clips"][n_ok]["start_frame"] + 40) if n_ok < len(r["clips"]) else None, "separator": r["clips"][0]["display_frames"] + 2}
    for k, j in idx.items():
        if j is not None:
            Image.fromarray(rd.get_data(j)).save(O / "stills" / f"panel_{i}_{k.replace(' ', '_')}.jpg", quality=88)
    rd.close()
(O / "qualitative_manifest.json").write_text(json.dumps(dict(fps=FPS, clip_seconds=CLIP_S, separator_frames=WHITE_F, warning="Curated qualitative examples, not an estimate of success rate", panels=M), indent=1, default=str))
if len(files) == 9:
    combine(files, O / "mosaic_4k.mp4"); combine(files, O / "mosaic_1080.mp4", scale="1920:1080")
