"""Phase 2.15b: geometric descriptors of the held tools that decide whether the scoop (lever) family applies — computed from the tool's collision
geometry only (no names in the rule): protrusion (length beyond the gripper along the tool axis), the cross-section of the last 3 cm of the tip
(min / max extent), and the thinnest cross-section anywhere along the tool. Rule (declared here): thin end = tip min extent <= 2.0 cm and protrusion >= 6 cm (revised 12:45 after reading the descriptors: the collision hulls inflate thin parts, a 1.6 cm bar kept only fork and wrench).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v215b/tooldesc215b.py [--tools ycb:031_spoon ...]"""
import argparse, json
import numpy as np
from opportunistic_play.envs.effectors import EffectorGeometry as ToolGeometry

ap = argparse.ArgumentParser(); ap.add_argument("--tools", nargs="*", default=None); ap.add_argument("--out", default="results/phase_2_15b/tool_descriptors.json"); a = ap.parse_args()
D = json.load(open("results/phase_2_15/DESIGN_215.json")); tools = a.tools or D["tools"]; out = {}
for t in tools:
    g = ToolGeometry(t); B = np.asarray(g.body, float); z = B[:, 2]; zmax = z.max(); tip = B[z > zmax - 0.03]
    ext = lambda P: np.ptp(P[:, :2], 0) if len(P) else np.array([np.nan, np.nan])
    e_tip = ext(tip); slabs = [ext(B[(z > z0) & (z <= z0 + 0.02)]) for z0 in np.arange(z.min(), zmax, 0.02)]; thin = min((float(np.min(s)) for s in slabs if np.all(np.isfinite(s)) and len(s)), default=float("nan"))
    out[t] = dict(protrusion_cm=round(100 * float(g.protrusion), 1), tip_min_extent_cm=round(100 * float(e_tip.min()), 1), tip_max_extent_cm=round(100 * float(e_tip.max()), 1), thinnest_slab_cm=round(100 * thin, 1), bbox_cm=(100 * np.ptp(np.asarray(g.bbox), 0)).round(1).tolist(),
                  thin_end=bool(e_tip.min() <= 0.0201 and g.protrusion >= 0.06))
    print(f"{t:32s} protrusion {out[t]['protrusion_cm']:5.1f} cm  tip extent {out[t]['tip_min_extent_cm']:4.1f} x {out[t]['tip_max_extent_cm']:4.1f} cm  thinnest slab {out[t]['thinnest_slab_cm']:4.1f} cm  bbox {out[t]['bbox_cm']}  thin_end={out[t]['thin_end']}")
json.dump(out, open(a.out, "w"), indent=1); print("eligible:", [t for t, v in out.items() if v["thin_end"]])
