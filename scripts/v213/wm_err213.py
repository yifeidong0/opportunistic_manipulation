"""Phase 2.13 copy of scripts/v210b/wm_err210b.py: reads the held tool from the 2.13 index manifest (ctx) and groups the held-out rollouts by the
play arm that produced them (arm:U / S / G0 / G1 / G1s). Otherwise unchanged (free-running error by realised motion class, no-motion baseline, 10/30/60 ticks)."""
"""Free-running world-model error on saved labelled rollouts, by what really happened, with the no-motion baseline (Phase 2.10; extends
scripts/v2/wm_err29.py). Same rollouts for every model. Classes (first match): tipped (settled tilt of the gravity direction > 25 deg), fell back
(tilt peaked > 20 deg, ended below 25), slid (COM moved > 2 cm, no tip), stayed. Each rollout is also tagged fixture-contact if the object touched a
fixture. Reported at 10 / 30 / 60 ticks: mean, median, 90th percentile of rotation error (deg), COM position error (cm) and their combination
normalised by the task tolerances (Phase 2.10b: rot / 30 deg + pos / 3 cm), the gate quantity; for tipped rollouts the tip onset
(first tick above 25 deg) predicted vs real: detected share and median absolute onset error (ticks).
  python scripts/v210/wm_err210.py --roots results/oplay210/play/val7 --wm a=results/oplay28c/wm/a r0=results/oplay210/wm/r0 --out results/oplay210/wm_err/val7.json"""
import argparse, glob, json, os
POS_TOL_CM = 3.0                                   # Phase 2.10b position tolerance (copy of scripts/v210/wm_err210.py otherwise unchanged)
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.objects import ObjectModel

ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+"); ap.add_argument("--wm", nargs="+"); ap.add_argument("--out"); ap.add_argument("--max-groups", type=int, default=400); ap.add_argument("--seed", type=int, default=210); ap.add_argument("--groups-per-scene", type=int, default=2, help="decision states per scene (each holds up to 8 labelled rollouts from one saved state)")
a = ap.parse_args(); dev = os.environ.get("OPLAY_DEVICE", "cpu"); W = {k.split("=")[0]: load_any(k.split("=")[1]).to(dev) for k in a.wm}; rng = np.random.default_rng(a.seed); TK = (10, 30, 60)
for w in W.values():
    w.tcp_mode = "projected"
G = []
for r in a.roots:
    for f in sorted(glob.glob(f"{r}/*/*/ds/index.json")):
        I = json.loads(Path(f).read_text())
        for i, sc in enumerate(I["scenes"]):
            if (Path(f).parent / f"sc_{i:05d}.npz").exists():
                G.append((f, i, sc, I["manifest"]["object_spec"], I["manifest"]["args"].get("tool") or I["manifest"]["ctx"]["tool"]))
rng.shuffle(G); G = G[:a.max_groups]; E = {}; ON = {}; n_r = 0
key = lambda m, c, t: E.setdefault(m, {}).setdefault(c, {}).setdefault(t, [])
tilt = lambda Rs, R0: np.degrees(np.arccos(np.clip(Rs.inv().apply([0, 0, -1.0]) @ R0.inv().apply([0, 0, -1.0]), -1, 1)))
OBJ = {}
def geo(A, B):
    """Geodesic angle (deg) between stacks of rotation matrices."""
    tr = np.einsum("...ij,...ij->...", A, B); return np.degrees(np.arccos(np.clip((tr - 1) / 2, -1, 1)))
for gi, (f, i, sc, spec, tool) in enumerate(G):
    if gi % 50 == 0:
        print(gi, "of", len(G), "groups", flush=True)
    key_ = json.dumps(spec, sort_keys=True)
    if key_ not in OBJ:
        OBJ[key_] = ObjectModel.from_spec(spec)
    z = dict(np.load(Path(f).parent / f"sc_{i:05d}.npz", allow_pickle=True)); obj = OBJ[key_]; fx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]] or None; By = {}
    for k in z:
        if k.endswith("/cube_q"):
            By.setdefault(tuple(np.round(z[k][0], 3)), []).append(k.split("/")[0])
    for J in list(By.values())[:a.groups_per_scene]:
        J = [j for j in J if len(z[f"{j}/action"]) >= 12][:8]
        if not J:
            continue
        # rollouts only as long as the longest reported horizon
        H = min(max(TK) + 1, max(len(z[f"{j}/action"]) for j in J)); A = np.zeros((len(J), H, 7), np.float32); tp = np.zeros((len(J), 3), np.float32); tR = np.zeros((len(J), 3, 3), np.float32)
        for n, j in enumerate(J):
            x = z[f"{j}/action"][:H]; A[n, :len(x)] = x; tp[n] = z[f"{j}/tcp_p"][0]; tR[n] = wxyz_to_R(z[f"{j}/tcp_q"][0]).as_matrix()
        j = J[0]; m0 = dict(p=z[f"{j}/cube_p"][0], q=z[f"{j}/cube_q"][0], v=z[f"{j}/cube_v"][0], w=z[f"{j}/cube_w"][0], tcp_p=z[f"{j}/tcp_p"][0], tcp_q=z[f"{j}/tcp_q"][0], tcp_v=z[f"{j}/tcp_v"][0], tcp_w=z[f"{j}/tcp_w"][0]); RO = {}
        for m, w in W.items():
            w.set_object(obj); w.ensure_effector(tool); ro = w.rollout_core(w.state_from_measure(m0, fx), A, tp, tR); RO[m] = (ro["cube_R"], ro["cube_p"])
        for n, j in enumerate(J):
            Q = z[f"{j}/cube_q"]; Rt = R.from_quat(Q[:, [1, 2, 3, 0]]); Ct = z[f"{j}/cube_p"] + Rt.apply(np.asarray(obj.hull.center_mass, float)); Mt = Rt.as_matrix(); ti = np.degrees(np.arccos(np.clip(Mt[:, 2, :] @ Mt[0, 2, :], -1, 1)))
            c = "tipped" if ti[-1] > 25 else "fell back" if ti.max() > 20 else ("slid" if np.linalg.norm(Ct[-1, :2] - Ct[0, :2]) > 0.02 else "stayed"); fxc = bool((z[f"{j}/tokens"][:, 2, 0] > 0).any()) if f"{j}/tokens" in z else False; n_r += 1
            gp = None; arm = f.split("wmdata/")[1].split("/")[0].split("_")[0] if "wmdata/" in f else None   # Phase 2.13: group by the play arm that produced the held-out rollouts
            extra = (f"arm:{arm}",) if arm else ()
            for cls in (c, "fixture contact" if fxc else None, "all", *extra):
                if cls is None:
                    continue
                for t in TK:
                    if t < len(Q):
                        key("no motion", cls, t).append((float(geo(Mt[t], Mt[0])), 100 * float(np.linalg.norm(Ct[t] - Ct[0]))))
                        for m in W:
                            key(m, cls, t).append((float(geo(RO[m][0][n, t - 1], Mt[t])), 100 * float(np.linalg.norm(RO[m][1][n, t - 1] - Ct[t]))))
            if c == "tipped":
                t_true = int(np.argmax(ti > 25))
                for m in W:
                    Pm = RO[m][0][n, :min(H, len(Q) - 1)]; tp_ = np.degrees(np.arccos(np.clip(Pm[:, 2, :] @ Mt[0, 2, :], -1, 1))); hit = bool((tp_ > 25).any()); ON.setdefault(m, []).append((hit, abs(int(np.argmax(tp_ > 25)) + 1 - t_true) if hit else None))
def st(v):
    """Rotation (deg) and COM position (cm) errors side by side, and the combined error normalised by the task tolerances: rot / 30 deg + pos / 5 cm
    (the same weighting as the planner's masked goal error). A model is preferred only if the combined error falls and neither part rises materially."""
    r = np.array([e[0] for e in v]); p = np.array([e[1] for e in v]); c = r / 30.0 + p / POS_TOL_CM
    return dict(n=len(v), rot_mean=round(float(r.mean()), 1), rot_median=round(float(np.median(r)), 1), rot_p90=round(float(np.percentile(r, 90)), 1), pos_cm_mean=round(float(p.mean()), 2), pos_cm_median=round(float(np.median(p)), 2), pos_cm_p90=round(float(np.percentile(p, 90)), 2), comb_mean=round(float(c.mean()), 3), comb_median=round(float(np.median(c)), 3), comb_p90=round(float(np.percentile(c, 90)), 3))
T = {m: {c: {str(t): st(v) for t, v in sorted(d.items()) if len(v) >= 10} for c, d in x.items()} for m, x in E.items()}
O = {m: dict(n=len(v), detected=round(float(np.mean([h for h, _ in v])), 3), onset_err_median=(float(np.median([e for h, e in v if h])) if any(h for h, _ in v) else None)) for m, v in ON.items()}
print(n_r, "rollouts; at 30 ticks: rotation deg / position cm / combined (rot/30 + pos/5)", flush=True)
for m, x in T.items():
    print(f"  {m:10s} " + "  ".join(f"{c}: {d['30']['rot_mean']}/{d['30']['pos_cm_mean']}/{d['30']['comb_mean']}" for c, d in x.items() if "30" in d), flush=True)
print("tip onset", json.dumps(O), flush=True)
Path(a.out).parent.mkdir(parents=True, exist_ok=True); t_ = a.out + ".tmp"; json.dump(dict(rollouts=n_r, roots=a.roots, models=a.wm, table=T, tip_onset=O), open(t_, "w"), indent=1); os.replace(t_, a.out)
