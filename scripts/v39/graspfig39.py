"""Phase 3.9 grasp gallery (diagnosis figure). tiles: render every G39 grasp of the 20 core tools at the arm's start pose (rigid attachment at
T_GT, object parked away), one PNG per grasp. sheets: one sheet per tool (tiles in bank order) annotated with grasp id, family, station /
roll, repertoire-capability score (results/phase_3_9/graspcap, mean progress over k states, feasible count) and a red frame on the chosen grasp
(GRASP_OPT_39.json when present). Renders recorded geometry only; nothing is staged.
  PYTHONPATH=src python scripts/v39/graspfig39.py tiles [--tools ...] ;  python scripts/v39/graspfig39.py sheets"""
import json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
D = Path("docs/cross_effector_wm_3_9"); C = json.load(open(D / "CATALOG_39.json")); OUT = Path("results/phase_3_9/figures/grasps"); TILES = OUT / "tiles"


def tiles(tools):
    import torch
    from opportunistic_play.phase35.env35 import make_rigid_env
    from opportunistic_play.planning.eval28 import object_spec
    TILES.mkdir(parents=True, exist_ok=True); split = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); tw = np.asarray(C["T_WG_start"], float)[:3, 3]
    cam = [[float(tw[0] + 0.30), float(tw[1] - 0.36), float(tw[2] + 0.02)], [float(tw[0]), float(tw[1]), float(tw[2] - 0.05)]]
    for tool in tools:
        for gid in C["tools"][tool]["grasp_ids_39"]:
            f = TILES / f"{gid.replace(':', '_')}.png"
            if f.exists():
                continue
            G = C["grasps"][gid]; env = make_rigid_env(tool, np.asarray(G["T_GT"], float), grasp_width=G["width"], tool_collision=C["tools"][tool]["collision"], object_spec=object_spec(split, "036_wood_block"), render=True, render_size=(640, 480), cam=cam); u = env.unwrapped
            try:
                u.set_start(np.array([0.35, 0.35, 0.03]), np.array([1.0, 0.0, 0.0, 0.0]), 0.0); env.reset(seed=0)
                for _ in range(2):
                    u.step(torch.zeros(1, 7))
                im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im)
                from PIL import Image
                tmp = f.with_suffix(".tmp.png"); Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)).save(tmp); tmp.replace(f); print(gid, flush=True)
            finally:
                env.close()


def sheets():
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22); small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    opt = json.loads((D / "GRASP_OPT_39.json").read_text())["choice"] if (D / "GRASP_OPT_39.json").exists() else {}
    for tool in C["core39"]:
        cap = {}; cf = Path("results/phase_3_9/graspcap") / f"{tool[4:]}.json"
        if cf.exists():
            R = json.loads(cf.read_text())["grasps"]
            cap = {g: (float(np.mean([v.get("progress", 0.0) if v.get("feasible") else 0.0 for v in s.values()])), sum(v.get("feasible", False) for v in s.values()), len(s)) for g, s in R.items() if s}
        gl = C["tools"][tool]["grasp_ids_39"]; W, H, cols = 640, 540, 4; rows = (len(gl) + cols - 1) // cols; sheet = Image.new("RGB", (W * cols, H * rows + 60), "white"); d = ImageDraw.Draw(sheet)
        d.text((16, 14), f"{tool[4:]} — G39 grasp bank ({len(gl)} grasps); score = route-pool capability (mean simulated progress over shared training states); red = chosen", fill="black", font=font)
        for k, gid in enumerate(gl):
            x, y = (k % cols) * W, 60 + (k // cols) * H; f = TILES / f"{gid.replace(':', '_')}.png"
            if f.exists():
                sheet.paste(Image.open(f).convert("RGB"), (x, y))
            G = C["grasps"][gid]; c = cap.get(gid); txt = f"{gid.split(':')[1]}  {G['family']}  station {G['station_frac']:.2f}  roll {G['roll_deg']:.0f}°"
            d.rectangle([x, y + 480, x + W, y + H], fill="white"); d.text((x + 10, y + 486), txt, fill="black", font=small)
            d.text((x + 10, y + 510), "capability " + (f"{c[0]:.3f} (feasible {c[1]}/{c[2]})" if c else "pending"), fill="black", font=small)
            if opt.get(tool) == gid:
                d.rectangle([x + 2, y + 2, x + W - 3, y + H - 3], outline=(220, 30, 30), width=8)
        OUT.mkdir(parents=True, exist_ok=True); tmp = OUT / f"sheet_{tool[4:]}.tmp.jpg"; sheet.save(tmp, quality=90); tmp.replace(OUT / f"sheet_{tool[4:]}.jpg"); print("sheet", tool, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "tiles":
        tiles(sys.argv[3:] if len(sys.argv) > 2 and sys.argv[2] == "--tools" else C["core39"])
    else:
        sheets()
