"""Phase 5.5b visual QA of sampled start files (scripts/v55b/mkstarts55b.py): one rendered frame per start (same renderer, camera rule and
rail / table as the videos), with the family, face, rail contact and the footprint's distance to the table edge and rail side, as a contact sheet.
  P39_CTX=p55 ... PYTHONPATH=src python scripts/v55b/startqa55b.py --starts 'results/phase_5_5b/smoke/starts/*/start_*.pt' --out results/phase_5_5b/smoke/startqa.png"""
import argparse, glob, json, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "v55"))
import mpcvid55 as V


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--starts", required=True); ap.add_argument("--out", required=True); ap.add_argument("--max", type=int, default=16); a = ap.parse_args()
    fs = sorted(glob.glob(a.starts))[:a.max]; P5, P38 = V.P5, V.P38; sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; tiles = []
    for f in fs:
        st = torch.load(f, weights_only=False); cid = int(st["cont_id"])
        C = P5.Collector5(argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5590, pool=30, k=1, decisions=1, settle=14, scene_limit=1, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True), json.loads(P38.P31.split_file().read_text()), grasp, "B")
        sc = C.scene5(cid); V.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{k}", center=f_["center"], half=f_["half"], yaw=f_.get("yaw", 0.0), mu=f_.get("mu", 0.6)) for k, f_ in enumerate(sc["fixtures"])]
        xy = np.asarray(st["com0"][:2], float); cam = V.V5.cam5(xy, np.asarray(st["goal"]["xy"], float) if st["goal"].get("scored_pos") else xy)
        env = P38.make_rigid_env(P5.ASSETS["tool"], C.T_GT, grasp_width=grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx, render=True, render_size=(V.v.VW, V.v.VH), cam=cam, markers=[], ghosts=[]); u = env.unwrapped; env.reset(seed=int(sc["seed"]))
        try:
            u.set_state_dict(V.to_torch(st["state"], u.get_state_dict()) if hasattr(V, "to_torch") else __import__("play36gr").to_torch(st["state"], u.get_state_dict())); im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im)
        finally:
            env.close()
        t = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8)); d = ImageDraw.Draw(t); s = st["sample"]
        d.rectangle([0, 0, V.v.VW, 22], fill=(20, 20, 20)); d.text((6, 4), f"{s['family']} {cid} · face {s['face']} · rail {s['rail_contact']} · COM to edge {100 * s['edge_dist_m']:.1f} cm · goal {s['goal_kind']} {s['goal_face']}", fill=(255, 255, 255)); tiles.append(t)
    W, H = V.v.VW, V.v.VH; cols = 4; rows = (len(tiles) + cols - 1) // cols; sheet = Image.new("RGB", (cols * W // 2, rows * H // 2), (255, 255, 255))
    for k, t in enumerate(tiles):
        sheet.paste(t.resize((W // 2, H // 2)), ((k % cols) * W // 2, (k // cols) * H // 2))
    sheet.save(a.out); print("STARTQA_DONE", a.out, len(tiles), flush=True)


if __name__ == "__main__":
    main()
