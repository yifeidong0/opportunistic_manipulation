"""Phase 3.2 grasp-synthesis figure for one tool: every bank grasp physically acquired from the nest (corrected servo, half-speed transport to the
ready pose), then one close-up render; tiles labelled with grasp id, family, affordance (which end is exposed to the object), split (seen / HELD-OUT),
matrix use, realized-vs-requested grasp error, load capacity from the screen. A header gives the tool, mass estimate, length, the screening funnel
and the held-out family. A grasp that fails to re-acquire is shown as such (no substitute).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v32/atlas32.py --tool ycb:031_spoon -> results/phase_3_2/figures/grasp_synthesis_<asset>.png"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import make_phys_env

BANK = json.load(open("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json")); FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FONTR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
TW, TH = 420, 315; CAM = ([-0.04, -0.34, 0.27], [-0.22, -0.10, 0.14])


def rel(T_a, T_b):
    d = np.linalg.inv(np.asarray(T_a)) @ np.asarray(T_b); return 1000 * float(np.linalg.norm(d[:3, 3])), float(np.degrees(np.linalg.norm(R.from_matrix(d[:3, :3]).as_rotvec())))


def tile(tool, gid, g):
    env = make_phys_env(tool, tool_collision=BANK["tools"][tool]["collision"], render=True, render_size=(TW, TH), cam=CAM); u = env.unwrapped; env.reset(seed=7); note = None
    try:
        acq = u.acquire(np.asarray(g["T_GT_requested"]))
        if acq["ok"]:
            ok_r, n_r, ret = u.go_ready()
            for _ in range(5):
                u.step(torch.zeros(1, 7))
            m = u.measure(); mm, dg = rel(g["T_GT_requested"], m["T_GT"]); note = f"held: {mm:.0f} mm / {dg:.0f}° from requested" if m["retained"] else "DROPPED in transport"
        else:
            note = f"re-acquisition failed ({acq['reason']})"
        im = env.render(); im = im[0].cpu().numpy() if torch.is_tensor(im) else np.asarray(im); im = Image.fromarray(np.asarray(im)[..., :3].astype(np.uint8))
    finally:
        env.close()
    return im, note


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); a = ap.parse_args(); T = BANK["tools"][a.tool]; G = sorted([(k, v) for k, v in BANK["grasps"].items() if v["tool"] == a.tool], key=lambda kv: (kv[1]["split"] != "train", kv[1]["family"], kv[1]["station_frac"]))
    f1 = ImageFont.truetype(FONT, 15); f2 = ImageFont.truetype(FONTR, 13); f3 = ImageFont.truetype(FONT, 20); cols = 4; rows = (len(G) + cols - 1) // cols; CH = 74; HH = 92
    can = Image.new("RGB", (cols * TW, HH + rows * (TH + CH)), (250, 250, 247)); d = ImageDraw.Draw(can); fn = T["funnel"]
    d.text((12, 8), f"Grasp synthesis — {a.tool[4:].replace('_', ' ')}  ({T['category']}; working part: {T.get('note')}; conventional end: {'yes' if T['conventional'] else 'none'})", font=f3, fill=(20, 20, 20))
    d.text((12, 36), f"mass {T['mass_kg']:.3f} kg (estimate: density × hull volume) · length {100 * T['length_m']:.1f} cm · proposals {fn['n_proposed']} → geometry-feasible {fn['n_geometry_feasible']} → physically screened {fn['n_screened']} → acquired {fn['n_acquired']} → stable {fn['n_stable']} → clusters {fn['n_clusters']} → bank {len(G)}", font=f2, fill=(40, 40, 40))
    d.text((12, 58), f"held-out family: {T.get('held_out_family') or T.get('split_mode')} · blue = seen (play + training), red = HELD-OUT (never in play); ★ = used in the evaluation matrix · each image: the grasp physically re-acquired from the nest and carried to the ready pose", font=f2, fill=(40, 40, 40))
    for n, (gid, g) in enumerate(G):
        im, note = tile(a.tool, gid, g); x = (n % cols) * TW; y = HH + (n // cols) * (TH + CH); can.paste(im, (x, y)); col = (40, 110, 210) if g["split"] == "train" else (205, 50, 40)
        d.rectangle([x, y, x + TW - 1, y + TH - 1], outline=col, width=3)
        d.text((x + 8, y + TH + 4), f"{'★ ' if g.get('matrix') else ''}{gid}  [{'seen' if g['split'] == 'train' else 'HELD-OUT'}]", font=f1, fill=col)
        d.text((x + 8, y + TH + 23), f"{g['family']} · {g['affordance']} · station {g['station_frac']:.2f} L · roll {np.degrees(g['roll']):+.0f}°", font=f2, fill=(30, 30, 30))
        d.text((x + 8, y + TH + 41), f"screen: load ≥ {g.get('load_cap_N')} N, torque ≥ {g.get('torque_cap_Nm')} N·m · cluster of {g.get('cluster_size', 1)}", font=f2, fill=(70, 70, 70))
        d.text((x + 8, y + TH + 57), note or "", font=f2, fill=(150, 30, 30) if note and ("fail" in note or "DROP" in note) else (70, 70, 70))
    out = Path("results/phase_3_2/figures") / f"grasp_synthesis_{a.tool[4:]}.png"; tmp = out.with_suffix(".tmp.png"); can.save(tmp); tmp.replace(out); print("wrote", out, len(G), "grasps")


if __name__ == "__main__":
    main()
