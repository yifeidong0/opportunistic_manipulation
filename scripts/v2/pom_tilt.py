"""Is a specialist better at tilts? Outcome model fitted only on decision states that need a tilt (required rotation has over 30 deg of horizontal axis), compared with the general model on the same held-out tilt states.  python scripts/v2/pom_tilt.py"""
import os, pickle
from pathlib import Path
import numpy as np, torch
from scipy.spatial.transform import Rotation as R
from opportunistic_play.models.pom28 import POM, decode_rv, load_records, train
c = Path("results/oplay28b/pom/cache_v2.pkl")
if not c.exists():
    pickle.dump(load_records(["results/oplay28b/practice/r1", "results/oplay28b/practice/r2"], use_qs=False), open(c, "wb"), protocol=4)
data, meta = pickle.load(open(c, "rb")); gid = np.array([m[2] for m in meta]); req = data["GV"][:, :3]; tilt = np.degrees(np.linalg.norm(req[:, :2], axis=1)) > 30; keep = tilt & (gid >= 0); print(len(meta), "records,", keep.sum(), "tilt", flush=True)
idx = np.where(keep)[0]; d2 = {k: v[idx] for k, v in data.items()}; m2 = [meta[i] for i in idx]; train(d2, m2, "results/oplay28b/pom/tilt1", (), 12000, 3, 512, device=os.environ.get("OPLAY_DEVICE", "cpu"), n_prim=52, n_y=10, film=True, w_rank=1.0, tau=0.15)
rng = np.random.default_rng(0); n = len(m2); gt = gid[idx]; h = rng.random(n) < 0.1; u, inv = np.unique(gt, return_inverse=True); hg = rng.random(len(u)) < 0.1; V = np.where(hg[inv])[0]; dev = os.environ.get("OPLAY_DEVICE", "cpu"); T = {k: torch.as_tensor(d2[k][V], device=dev) for k in ("P", "SO", "ST", "SF")}; az = np.array([m[3] for m in m2])[V]; Q = np.array([m[4] for m in m2])[V]; Qg = np.array([m[5] for m in m2])[V]; G = gt[V]; Y = d2["Y"][V]
def score(path):
    pom = POM.load(path); pom.net.eval(); pom.net.to(dev); M = pom.net.M; Pr = np.zeros((len(V), 3)); Pm = np.zeros(len(V))
    with torch.no_grad():
        for b in np.array_split(np.arange(len(V)), max(1, len(V) // 512)):
            t = lambda k: T[k][b][None].repeat(M, *([1] * T[k][b].dim())); o = pom.net(t("P"), t("SO"), t("ST"), t("SF")); Pr[b] = decode_rv(o, t("P")).mean(0).cpu().numpy(); Pm[b] = torch.sigmoid(o[..., 6]).mean(0).cpu().numpy()
    c_, s_ = np.cos(az), np.sin(az); W = lambda v: np.stack([c_ * v[:, 0] - s_ * v[:, 1], s_ * v[:, 0] + c_ * v[:, 1], v[:, 2]], -1); Rq = R.from_quat(Q[:, [1, 2, 3, 0]]); Rg = R.from_quat(Qg[:, [1, 2, 3, 0]]); ep = np.degrees((Rg * (R.from_rotvec(W(Pr)) * Rq).inv()).magnitude()); et = np.degrees((Rg * (R.from_rotvec(W(Y[:, :3])) * Rq).inv()).magnitude()); en = np.degrees((Rg * Rq.inv()).magnitude()); ep = Pm * ep + (1 - Pm) * en; r = []; hit = can = 0
    for g in np.unique(G):
        b = np.where(G == g)[0]
        if len(b) >= 4:
            i = b[np.argmin(ep[b])]; r.append(et[i] - et[b].min()); hit += et[i] <= 35; can += et[b].min() <= 35
    return round(float(np.mean(r)), 2), hit, can, len(r)
for n_ in ("results/oplay28b/pom/tilt1", "results/oplay28b/pom/p2"):
    print(n_, score(n_), flush=True)
