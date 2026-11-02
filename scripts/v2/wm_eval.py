"""Fixed prediction test of a world model: free-running rollouts on held-out windows, split by regime, against no-motion and constant-velocity baselines. Windows are drawn once from the seed, so every model sees the same ones.
Regimes are read from the true future of each window: all, contact (robot contact at the start or within 5 ticks), moved (true rotation over the horizon above 10 deg or translation above 2 cm), first_contact (no robot contact now, contact within the horizon).
  python scripts/v2/wm_eval.py --ckpt X --roots R... [--objects a,b] [--held-out] --out metrics.json"""
import argparse, json, os
from pathlib import Path
import numpy as np, torch
from opportunistic_play.common import dump_json
from opportunistic_play.models import so3
from opportunistic_play.models.train28 import Data
from opportunistic_play.models.wm28 import load_any
ap = argparse.ArgumentParser(); ap.add_argument("--ckpt", required=True); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--objects", default=None); ap.add_argument("--n-fix", dest="n_fix", type=int, default=0); ap.add_argument("--held-out", action="store_true", help="every window of these objects counts"); ap.add_argument("--n", type=int, default=2000); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", default=None); ap.add_argument("--soft", action="store_true", help="expected motion instead of a hard gate in rollouts"); a = ap.parse_args()
dev = os.environ.get("OPLAY_DEVICE", "cpu"); wm = load_any(a.ckpt); wm.to(dev); allowed = set(a.objects.split(",")) if a.objects else None; dirs = sorted(p.parent for r in a.roots for p in Path(r).glob("*/*/ds/index.json")); dirs = [d for d in dirs if allowed is None or d.parent.parent.name in allowed]
D = Data(wm, dirs, dev, val_frac=1.0 if a.held_out else 0.2, seed=0, n_fix=a.n_fix); wm._stack(); wm.net.eval(); H = (1, 5, 15, 30); Hm = max(H); M = wm.n_members; rng = np.random.default_rng(a.seed); idx = np.where(D.val & (D.left_np >= Hm))[0]; idx = rng.choice(idx, min(a.n, len(idx)), replace=False); i0 = torch.as_tensor(np.tile(idx, M), device=dev); s = D.state(i0); s0 = dict(s); act = D.active[:, 0].cpu().numpy(); res = {}; N = len(idx); P = {}; R0 = {}
with torch.no_grad():
    for k in range(Hm):
        q = D.a[i0 + k]; y, RF, aux = wm.predict(s, q); s = wm.compose(s, q, y, RF, aux, hard=not a.soft)
        if k + 1 in H:
            t = D.state(i0 + k + 1); rm = so3.mean_rotation(s["cR"].reshape(M, -1, 3, 3), 0); tR = t["cR"].reshape(M, -1, 3, 3)[0]; e = torch.rad2deg(so3.geodesic(rm, tR)).cpu().numpy(); cm = s["com"].reshape(M, -1, 3).mean(0); tc = t["com"].reshape(M, -1, 3)[0]; p = 100 * (cm - tc).norm(dim=-1).cpu().numpy()
            R0_ = s0["cR"].reshape(M, -1, 3, 3)[0]; c0 = s0["com"].reshape(M, -1, 3)[0]; e0 = torch.rad2deg(so3.geodesic(R0_, tR)).cpu().numpy(); p0 = 100 * (c0 - tc).norm(dim=-1).cpu().numpy(); dt = 0.1 * (k + 1); w0 = s0["cw"].reshape(M, -1, 3)[0]; v0 = s0["cv"].reshape(M, -1, 3)[0]; Rv = so3.exp(w0 * dt) @ R0_; ev = torch.rad2deg(so3.geodesic(Rv, tR)).cpu().numpy(); pv = 100 * (c0 + v0 * dt - tc).norm(dim=-1).cpu().numpy()
            Rel = so3.log(tR @ R0_.transpose(1, 2)); Rp = so3.log(rm @ R0_.transpose(1, 2)); cosv = ((Rel * Rp).sum(-1) / (Rel.norm(dim=-1) * Rp.norm(dim=-1)).clamp_min(1e-6)).cpu().numpy()
            cn = np.array([act[i:i + 6].max() > 0 for i in idx]); fc = np.array([act[i] == 0 and act[i:i + k + 2].max() > 0 for i in idx]); mv = (e0 > 10) | (p0 > 2); up0 = R0_[:, 2].cpu().numpy(); up1 = tR[:, 2].cpu().numpy(); tilt = np.degrees(np.arccos(np.clip((up0 * up1).sum(1), -1, 1))); rs = dict(all=np.ones(N, bool), contact=cn, moved=mv, first_contact=fc, toppling=tilt > 30, pivoting=(tilt > 10) & (tilt <= 30), sliding=(tilt <= 10) & mv, no_contact=~cn, settling=~cn & mv)
            for nm, m_ in rs.items():
                if m_.sum() < 5:
                    continue
                res.setdefault(nm, {})[f"h{k + 1}"] = dict(n=int(m_.sum()), rot=round(float(e[m_].mean()), 2), rot_med=round(float(np.median(e[m_])), 2), rot_static=round(float(e0[m_].mean()), 2), rot_cv=round(float(ev[m_].mean()), 2), pos_cm=round(float(p[m_].mean()), 2), pos_static=round(float(p0[m_].mean()), 2), pos_cv=round(float(pv[m_].mean()), 2), dir_cos=round(float(cosv[m_].mean()), 3))
print(json.dumps(res), flush=True)
if a.out:
    dump_json(dict(ckpt=a.ckpt, roots=a.roots, objects=a.objects, held_out=a.held_out, n=N, seed=a.seed, regimes=res), a.out)
