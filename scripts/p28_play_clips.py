"""Web clips of the rendered play episodes: one per object and tool pair, added to the page media list."""
import glob, json
from pathlib import Path
from opportunistic_play.reporting.build_site import poster, web_video
site = Path("artifacts/cross-object-2-8"); M = json.load(open(site / "data" / "media.json")); L = []
for d in sorted(glob.glob("results/oplay28/play_demo/*/*/ds/video")):
    a, e = d.split("/")[-4:-2]; V = sorted(glob.glob(d + "/*.mp4"))
    if not V:
        continue
    src = Path(V[-1] if len(V) < 2 else V[1]); w = web_video(src, site / "assets" / "videos" / f"play_{a}_{e}.mp4", max_w=640); p = poster(w, w.with_suffix(".jpg"), t=1.0); nm = lambda s: s.split("_", 1)[1].replace("_", " "); L.append(dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{p.name}", tag="play", cap=f"{nm(a)}, held {nm(e)}: goal-free play"))
M["play"] = L; json.dump(M, open(site / "data" / "media.json", "w"), indent=0); print(len(L), "play clips")
