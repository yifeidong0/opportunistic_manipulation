"""Phase 3.2 tool geometry probe: for one candidate tool, build the physical-tool assets (hull + coacd decomposition), the principal axis with the
geometric handle rule (+axis toward the thinner half), the cross-section width profile along the axis, the library mass, and a picture of the mesh
projected on its two principal planes with the axis ends labelled. Used to declare the category priors (which end is the conventional working part).
  PYTHONPATH=src python scripts/v32/tools32_probe.py --tool ycb:031_spoon -> results/phase_3_2/tools/<asset>.json / .png"""
import argparse, json, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import tool_assets
from opportunistic_play.grasps31.geometry import handle_axis, profile

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--coacd", type=int, default=1); a = ap.parse_args(); asset = a.tool.split(":")[1]; out = Path("results/phase_3_2/tools")
    A = tool_assets(asset, "hull"); V = A["V_mesh"]; ax, c, info = handle_axis(V); st, w = profile(V, ax, c)
    n_pieces = None
    if a.coacd:
        col = tool_assets(asset, "coacd")["collision"]
        try:
            import trimesh; n_pieces = len(trimesh.load(col, force="scene").geometry) if str(col).endswith((".glb", ".obj")) else None
        except Exception:
            n_pieces = None
    lib = json.loads(Path("configs/oplay/effector_library.json").read_text()).get(asset, {})
    U, S, Wt = np.linalg.svd(V - V.mean(0), full_matrices=False); e2 = Wt[1]; e3 = Wt[2]; t = (V - c) @ ax
    rec = dict(tool=a.tool, length=float(t.max() - t.min()), width_pos_half=info["mean_width_pos"], width_neg_half=info["mean_width_neg"], axis=ax.tolist(), extents_principal=[float(np.ptp(t)), float(np.ptp(V @ e2)), float(np.ptp(V @ e3))],
               min_width=float(np.nanmin(w)), max_width=float(np.nanmax(w)), width_profile=[[float(s), float(x)] for s, x in zip(st[::3], w[::3])], mass_lib=lib.get("mass"), lib_usable=lib.get("usable"), lib_reason=lib.get("reason"), coacd_collision=str(col) if a.coacd else None)
    (out / f"{asset}.json").write_text(json.dumps(rec, indent=1))
    # picture: two projections, colour by axial coordinate, '+ (thin / handle by rule)' and '- end' labels
    W, H = 900, 380; im = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 15)
    for k, (u_, v_) in enumerate(((ax, e2), (ax, e3))):
        P = np.stack([(V - c) @ u_, (V - c) @ v_], 1); s = 400 / max(np.ptp(P[:, 0]), 1e-6) * 0.9; x0 = 450 * k + 225; y0 = 200
        tn = (t - t.min()) / max(np.ptp(t), 1e-9)
        for (px, py), q in zip(P[::7], tn[::7]):
            col_ = (int(40 + 200 * q), 90, int(240 - 200 * q)); X, Y = x0 + s * px * 0.5, y0 - s * py * 0.5; d.point((X, Y), fill=col_)
        d.text((x0 + 0.45 * s * P[:, 0].max() - 30, 40), "+ end", font=f, fill=(200, 40, 40)); d.text((x0 + 0.45 * s * P[:, 0].min() - 10, 40), "- end", font=f, fill=(40, 40, 220))
    d.text((10, 10), f"{asset}  L={rec['length'] * 100:.1f} cm  mass(lib)={rec['mass_lib']}  + = thinner half (handle by the geometric rule)  red=+ blue=-", font=f, fill=(20, 20, 20))
    d.text((10, H - 25), f"mean width + half {info['mean_width_pos'] * 100:.1f} cm, - half {info['mean_width_neg'] * 100:.1f} cm; min/max cross-section {rec['min_width'] * 100:.1f}/{rec['max_width'] * 100:.1f} cm", font=f, fill=(20, 20, 20))
    im.save(out / f"{asset}.png"); print(json.dumps({k: v for k, v in rec.items() if k != "width_profile"}))


if __name__ == "__main__":
    main()
