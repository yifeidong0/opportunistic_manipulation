"""Free-running world-model rotation error against ticks on saved rollouts of objects no model trained on, by what really happened (tipped, tilted and fell back, stayed), with the no-motion baseline. Same rollouts for every model.
  python scripts/v2/wm_err29.py --roots dv d2 --wm a=results/oplay28c/wm/a w1=results/oplay29/wm/w1 --out docs/cross_effector_wm_2_9/WM_ERROR.json"""
import argparse, glob, json, os
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.models.wm28 import load_any
from opportunistic_play.objects import ObjectModel
ap = argparse.ArgumentParser(); ap.add_argument("--roots", nargs="+"); ap.add_argument("--wm", nargs="+"); ap.add_argument("--out"); ap.add_argument("--max-groups", type=int, default=500); ap.add_argument("--force-tool", action="store_true", help="diagnostic: the tool follows its logged pose instead of the model's prediction, so only the object is predicted"); a = ap.parse_args(); dev = os.environ.get("OPLAY_DEVICE", "cpu"); W = {k.split("=")[0]: load_any(k.split("=")[1]).to(dev) for k in a.wm}; rng = np.random.default_rng(29); TK = (5, 10, 15, 20, 30, 45, 60)
for w in W.values():
    w.tcp_mode = "projected"
import torch
@torch.no_grad()
def forced(wm, st0, A, J, z):
    """Ensemble rollout where the tool state is reset to the logged one after every step (zero after the log ends)."""
    wm.net.eval(); d = wm.dev; K, H, _ = A.shape; M = wm.n_members; s = {k: v[None].expand(M * K, *v.shape).clone() for k, v in st0.items()}; TP = np.zeros((K, H + 1, 3), np.float32); TR = np.zeros((K, H + 1, 3, 3), np.float32); TV = np.zeros((K, H + 1, 3), np.float32); TW = np.zeros((K, H + 1, 3), np.float32)
    for n, j in enumerate(J):
        L = len(z[f"{j}/tcp_p"]); TP[n, :L] = z[f"{j}/tcp_p"]; TP[n, L:] = z[f"{j}/tcp_p"][-1]; Rq = R.from_quat(z[f"{j}/tcp_q"][:, [1, 2, 3, 0]]).as_matrix(); TR[n, :L] = Rq; TR[n, L:] = Rq[-1]; TV[n, :L] = z[f"{j}/tcp_v"]; TW[n, :L] = z[f"{j}/tcp_w"]
    T = lambda x, h: torch.as_tensor(np.tile(x[:, h], (M,) + (1,) * (x.ndim - 2)), device=d)
    s["tp"], s["tR"], s["tv"], s["tw"] = T(TP, 0), T(TR, 0), T(TV, 0), T(TW, 0); At = torch.as_tensor(A, device=d).repeat(M, 1, 1); cR = []; cp = []
    for h in range(H):
        s, _ = wm.step_members(s, At[:, h], hard=True); s["tp"], s["tR"], s["tv"], s["tw"] = T(TP, h + 1), T(TR, h + 1), T(TV, h + 1), T(TW, h + 1); cR.append(s["cR"].reshape(M, K, 3, 3).cpu()); cp.append(s["com"].reshape(M, K, 3).cpu())
    from opportunistic_play.models import so3
    cR = torch.stack(cR, 2); cp = torch.stack(cp, 2); return dict(cube_R=so3.mean_rotation(cR, 0).numpy(), cube_p=cp.mean(0).numpy())


G = []
for r in a.roots:
    for f in sorted(glob.glob(f"results/oplay29/play/{r}/*/*/ds/index.json")):
        I = json.loads(Path(f).read_text())
        for i, sc in enumerate(I["scenes"]):
            if (Path(f).parent / f"sc_{i:05d}.npz").exists():
                G.append((f, i, sc, I["manifest"]["object_spec"], I["manifest"]["args"]["tool"]))
rng.shuffle(G); G = G[:a.max_groups]; E = {}; n_r = 0
def key(m, c, t):
    return E.setdefault(m, {}).setdefault(c, {}).setdefault(t, [])
for f, i, sc, spec, tool in G:
    z = dict(np.load(Path(f).parent / f"sc_{i:05d}.npz", allow_pickle=True)); obj = ObjectModel.from_spec(spec); fx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]] or None; By = {}
    for k in z:
        if k.endswith("/cube_q"):
            By.setdefault(tuple(np.round(z[k][0], 3)), []).append(k.split("/")[0])
    for J in By.values():
        J = [j for j in J if len(z[f"{j}/action"]) >= 8][:8]
        if not J:
            continue
        H = max(len(z[f"{j}/action"]) for j in J); A = np.zeros((len(J), H, 7), np.float32); tp = np.zeros((len(J), 3), np.float32); tR = np.zeros((len(J), 3, 3), np.float32)
        for n, j in enumerate(J):
            x = z[f"{j}/action"]; A[n, :len(x)] = x; tp[n] = z[f"{j}/tcp_p"][0]; tR[n] = wxyz_to_R(z[f"{j}/tcp_q"][0]).as_matrix()
        j = J[0]; m0 = dict(p=z[f"{j}/cube_p"][0], q=z[f"{j}/cube_q"][0], v=z[f"{j}/cube_v"][0], w=z[f"{j}/cube_w"][0], tcp_p=z[f"{j}/tcp_p"][0], tcp_q=z[f"{j}/tcp_q"][0], tcp_v=z[f"{j}/tcp_v"][0], tcp_w=z[f"{j}/tcp_w"][0]); RO = {}
        for m, w in W.items():
            w.set_object(obj); w.ensure_effector(tool); w.to(dev); ro = forced(w, w.state_from_measure(m0, fx), A, J, z) if a.force_tool else w.rollout_core(w.state_from_measure(m0, fx), A, tp, tR); RO[m] = (ro["cube_R"], ro["cube_p"])
        for n, j in enumerate(J):
            Q = z[f"{j}/cube_q"]; Rt = R.from_quat(Q[:, [1, 2, 3, 0]]); Ct = z[f"{j}/cube_p"] + Rt.apply(np.asarray(obj.hull.center_mass, float)); g = np.array([0, 0, -1.0]); d = Rt.inv().apply(g); ti = np.degrees(np.arccos(np.clip(d @ d[0], -1, 1))); c = "tipped" if ti[-1] > 25 else "fell back" if ti.max() > 20 else "stayed"; n_r += 1
            for t in TK:
                if t < len(Q):
                    key("no motion", c, t).append((float(np.degrees((Rt[t] * Rt[0].inv()).magnitude())), 100 * float(np.linalg.norm(Ct[t] - Ct[0]))))
                    for m in W:
                        key(m, c, t).append((float(np.degrees((R.from_matrix(RO[m][0][n, t - 1]) * Rt[t].inv()).magnitude())), 100 * float(np.linalg.norm(RO[m][1][n, t - 1] - Ct[t]))))
T = {m: {c: {str(t): dict(n=len(v), rot_mean=round(float(np.mean([e[0] for e in v])), 1), rot_median=round(float(np.median([e[0] for e in v])), 1), pos_cm_mean=round(float(np.mean([e[1] for e in v])), 2), pos_cm_median=round(float(np.median([e[1] for e in v])), 2)) for t, v in sorted(d.items()) if len(v) >= 10} for c, d in x.items()} for m, x in E.items()}
print(n_r, "rollouts", json.dumps({m: {c: d.get("30") for c, d in x.items()} for m, x in T.items()}), flush=True); t_ = a.out + ".tmp"; json.dump(dict(rollouts=n_r, roots=a.roots, models=a.wm, table=T), open(t_, "w"), indent=1); os.replace(t_, a.out)
