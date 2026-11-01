"""Per-object decision regret of a trained outcome model on the validation states of its own training run, to compare with single-object models.  python scripts/v2/pom_byobj.py <model dir> [--id]"""
import argparse, collections, json, pickle
import numpy as np, torch
from scipy.spatial.transform import Rotation as R
from opportunistic_play.models.pom28 import POM, decode_rv
ap = argparse.ArgumentParser(); ap.add_argument("model"); ap.add_argument("--id", action="store_true"); a = ap.parse_args()
data, meta = pickle.load(open("results/oplay28/pom/cache_p15.pkl", "rb")); n = len(meta); O = np.array([m[0] for m in meta]); gid = np.array([m[2] for m in meta]); rng = np.random.default_rng(0); h = rng.random(n) < 0.1; u, inv = np.unique(gid[gid >= 0], return_inverse=True); hg = rng.random(len(u)) < 0.1; h[gid >= 0] = hg[inv]
if a.id:
    S = sorted(set(O)); data["P"] = np.concatenate([data["P"], np.eye(len(S), dtype=np.float32)[[S.index(x) for x in O]]], 1)
pom = POM.load(a.model); pom.net.eval(); dev = "cuda" if torch.cuda.is_available() else "cpu"; pom.net.to(dev); B = collections.defaultdict(list)
az = np.array([m[3] for m in meta]); Q = np.array([m[4] for m in meta]); Qg = np.array([m[5] for m in meta]); Yt = data["Y"]; V = np.where(h & (gid >= 0))[0]; M = pom.net.M; Pr = np.zeros((len(V), 3)); Pm = np.zeros(len(V))
T = {k: torch.as_tensor(data[k], device=dev) for k in ("P", "SO", "ST", "SF")}
with torch.no_grad():
    for b in np.array_split(np.arange(len(V)), max(1, len(V) // 512)):
        i = V[b]; t = lambda k: T[k][i][None].repeat(M, *([1] * T[k][i].dim())); o = pom.net(t("P"), t("SO"), t("ST"), t("SF")); Pr[b] = decode_rv(o, t("P")).mean(0).cpu().numpy(); Pm[b] = torch.sigmoid(o[..., 6]).mean(0).cpu().numpy()
c, s = np.cos(az[V]), np.sin(az[V]); toW = lambda v: np.stack([c * v[:, 0] - s * v[:, 1], s * v[:, 0] + c * v[:, 1], v[:, 2]], -1); Rq = R.from_quat(Q[V][:, [1, 2, 3, 0]]); Rg = R.from_quat(Qg[V][:, [1, 2, 3, 0]]); ep = np.degrees((Rg * (R.from_rotvec(toW(Pr)) * Rq).inv()).magnitude()); et = np.degrees((Rg * (R.from_rotvec(toW(Yt[V, :3])) * Rq).inv()).magnitude()); en = np.degrees((Rg * Rq.inv()).magnitude()); ep = Pm * ep + (1 - Pm) * en
for g in np.unique(gid[V]):
    b = np.where(gid[V] == g)[0]
    if len(b) >= 4:
        B[O[V[b[0]]]].append((et[b[np.argmin(ep[b])]] - et[b].min(), et[b].mean() - et[b].min()))
for k, v in sorted(B.items()):
    x = np.array(v); print(k[:18].ljust(19), len(x), round(float(x[:, 0].mean()), 1), round(float(x[:, 1].mean()), 1), round(float(x[:, 0].mean() / max(x[:, 1].mean(), 1e-6)), 2))
A = np.concatenate([np.array(v) for v in B.values()]); print("all", len(A), round(float(A[:, 0].mean()), 1), round(float(A[:, 1].mean()), 1))
