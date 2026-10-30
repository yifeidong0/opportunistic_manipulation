"""Gate-0 failure taxonomy for flip90 trials (Phase 2.3 B1), from logged evaluation trials only (eval.json: th_hist, p_hist, tcp_hist,
q_hist, reason, t_success30). Categories (observed, exclusive, in this order):
  success_retained   success criterion met and error <= 30 deg at the end
  success_lost       criterion met, error > 30 deg at the end (flipped then disturbed)
  unsafe_force       trial ended on the 80 N safety rule
  unreachable        tool never came within 3 cm of the object surface (no contact attempt)
  no_tilt            contact distance reached, object never tilted beyond 15 deg from its start
  tilt_fell_back     object tilted >= 15 deg but returned to within 10 deg of the start orientation without a face change
  wrong_face         object changed resting face but the final error is > 30 deg (flipped the wrong way / too far)
  other
Reports counts per effector group (easy: apple, marker; hard: sugar box, fork; held-out) and overall."""
from __future__ import annotations

import glob, json, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

EASY = {"013_apple", "040_large_marker"}; HARD = {"004_sugar_box", "030_fork"}
SIZE = 0.057


_PROT = {}


def protrusion(eff: str) -> float:
    """Tool length beyond the TCP (m), from the effector geometry; the TCP itself never touches the object for long tools."""
    if eff not in _PROT:
        try:
            from opportunistic_play.envs.effectors import EffectorGeometry
            _PROT[eff] = float(EffectorGeometry(f"ycb:{eff}").protrusion)
        except Exception:
            _PROT[eff] = 0.0
    return _PROT[eff]


def classify(t: dict, eff: str = "") -> str:
    th = np.asarray(t["th_hist"]); p = np.asarray(t["p_hist"]); tcp = np.asarray(t["tcp_hist"]); q = np.asarray(t["q_hist"])
    if t.get("success30"):
        return "success_retained" if th[-1] <= 30 else "success_lost"
    if t.get("reason") == "unsafe_force":
        return "unsafe_force"
    dist = np.linalg.norm(tcp - p, axis=1) - SIZE * 0.87 - protrusion(eff)   # TCP-centre distance minus half diagonal and tool length: lower bound on tool-object distance
    if dist.min() > 0.03:
        return "unreachable"
    R0 = R.from_quat(np.roll(q[0], -1)); z0 = R0.apply([0, 0, 1.0])
    Rs = R.from_quat(np.roll(q, -1, axis=1)); zz = Rs.apply([0, 0, 1.0]) if len(q.shape) == 2 else None
    tilt = np.degrees(np.arccos(np.clip((Rs.apply(np.tile([0, 0, 1.0], (len(q), 1))) * z0).sum(1) if False else np.clip(np.einsum("ij,j->i", np.stack([r.apply([0, 0, 1.0]) for r in Rs]), z0), -1, 1), -1, 1)))
    down0 = int(np.argmax(-R0.inv().apply([0, 0, 1.0]) @ np.eye(3).T)) if False else None
    g_body = np.stack([r.inv().apply([0, 0, -1.0]) for r in Rs]); faces = np.concatenate([np.eye(3), -np.eye(3)])
    down = np.argmax(g_body @ faces.T, axis=1)
    if tilt.max() < 15:
        return "no_tilt"
    if down[-1] != down[0]:
        return "wrong_face"
    return "tilt_fell_back" if tilt[-1] < 10 else "other"


def main(groups):
    out = defaultdict(Counter)
    for g in groups:
        for ev in sorted(glob.glob(f"{g}/*/eval.json" if g.startswith("results/") else f"results/oplay22/{g}/*/eval.json")):
            e = json.loads(Path(ev).read_text()); eff = ev.split("/")[-2]
            grp = "easy" if eff in EASY else ("hard" if eff in HARD else "held-out")
            for t in e["trials"]:
                if t["goal_class"] != "flip90" or "p_hist" not in t:
                    continue
                c = classify(t, eff); out[grp][c] += 1; out["all"][c] += 1
    for k, c in out.items():
        n = sum(c.values()); print(k, n, {cat: f"{v} ({100 * v / n:.0f} %)" for cat, v in sorted(c.items(), key=lambda kv: -kv[1])})
    return out


if __name__ == "__main__":
    main(sys.argv[1:] or ["eval30/hyb_g2wide_a300", "eval30/lib1234_a300", "eval_ood/hyb_g2wide_a300", "eval_ood/lib1234_a300"])
