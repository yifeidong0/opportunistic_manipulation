"""Phase 5.5b planning-consistent outcome models (PLAN_55b improvement step and H5 progressive overfit).
Data = recorded decision groups (mpc55 / mpc55x --record): inputs exactly as the MPC builds them at decision time (rank55.Groups.tokens:
decision state, intended pre-contact tool pose, dry-run nominal commands, decision history, descriptor, primitive tokens), targets = the
simulated settled end of every admissible candidate from the same snapshot. Inputs are flattened as Ens54.flat (use_prim).
Heads (--head):
  term   plain regression (control): settled-end centre-of-mass offset (frame RF, / 0.1 m) and rotation relative to the decision rotation
         (frame RF, 6-D), + physical-loss logit; the Phase 5.4 terminal parameterisation, but trained on planning-time inputs.
  face   decomposed: P(motion mode) (none / planar / yaw / face change / lost), P(landing support face) (6 body faces), and, per landing face,
         the residual rotation from that face's canonical pose (the decision rotation tipped by the minimal rotation that puts the face down)
         plus the centre-of-mass offset; trained on the true face's slot; inference uses the argmax face (and P(face) for expected costs).
Ensemble of --members MLPs (512 x 3, bootstrap weights); face-change candidates up-weighted to --face-frac of each batch.
Splits: --train sources (training roots only) and --val sources (Dev55 / ValPred55, never trained on). --subset N trains on the first N
training groups (sha256 order) and reports TRAINING-set error (progressive overfit, H5).
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v55b/pc55b.py --head face --out results/phase_5_5b/models/pc_face"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55")
import rank55 as RK
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.models import so3

FACES = ("+c0", "-c0", "+c1", "-c1", "+c2", "-c2"); MODES = ("none", "planar", "yaw", "face", "lost")
TRAIN_SRC = ["results/phase_5_5/data/t0", "results/phase_5_5/data/t1", "results/phase_5_5/data/bagg", "results/phase_5_5/data/dagger1/labels"]
VAL_SRC = ["results/phase_5_5/eval/dev55", "results/phase_5_5/eval/valpred55"]


def face_of(Rm):
    v = -np.asarray(Rm)[2, :]; k = int(np.argmax(np.abs(v))); return f"{'+' if v[k] >= 0 else '-'}c{k}"


def canon(R0, f):
    """Decision rotation R0 (body -> world) tipped by the minimal world rotation that puts body face f ('+c1': body +y axis) down."""
    s = 1.0 if f[0] == "+" else -1.0; k = int(f[-1]); b = np.zeros(3); b[k] = s; d = R0 @ b; t = np.array([0.0, 0.0, -1.0]); ax = np.cross(d, t); n = np.linalg.norm(ax); c = float(np.clip(d @ t, -1, 1))
    if n < 1e-8:
        Q = np.eye(3) if c > 0 else R.from_rotvec(np.pi * np.array([1.0, 0, 0])).as_matrix()
    else:
        Q = R.from_rotvec(ax / n * np.arccos(c)).as_matrix()
    return Q @ R0


def pmode(R0, Re, c0, ce, lost):
    if lost:
        return 4
    if face_of(Re) != face_of(R0):
        return 3
    dR = Re @ R0.T; yaw = abs(np.degrees(np.arctan2(dR[1, 0], dR[0, 0]))); rot = np.degrees(R.from_matrix(dR).magnitude()); dc = np.linalg.norm(ce[:2] - c0[:2])
    return 2 if yaw >= 15 else (1 if (dc >= 0.01 or rot >= 5) else 0)


def build(src, split, keep=None):
    G = RK.Groups(src, 0, split=split, max_groups=100000)
    if keep:
        G.groups = [g for g in G.groups if g["tag"] in keep]
    flat = W.Ens54(1, 64, 1, head="term", use_prim=True, use_geom=False, use_nominal=True, use_desc=True)
    X, Y = [], []
    for gi, g in enumerate(G.groups):
        tok = G.tokens(gi, "cpu"); x = flat.flat(tok).numpy(); meta = tok["meta"]; RF = meta["RF"].numpy().astype(float); com_d = meta["com_d"].numpy().astype(float); R_d = meta["R_d"].numpy().astype(float)
        for j in range(len(g["cands"])):
            if not g["ok"][j]:
                continue
            Re = g["end_R"][j].astype(float); ce = g["end_com"][j].astype(float); lost = bool(g["lost"][j]); R0 = R_d[j]; fe = face_of(Re); fi = FACES.index(fe)
            Rc = canon(R0, fe); res = RF[j].T @ (Re @ Rc.T) @ RF[j]; rel = RF[j].T @ (Re @ R0.T) @ RF[j]; dcom = RF[j].T @ (ce - com_d[j]) / 0.1
            X.append(x[j]); Y.append(dict(g=gi, root=int(g["root"]), task=g["task"], d=int(g["d"]), j=j, mode=pmode(R0, Re, com_d[j], ce, lost), face=fi, lost=float(lost), res6=so3.rot6d(torch.as_tensor(res, dtype=torch.float32)[None])[0].numpy(), rel6=so3.rot6d(torch.as_tensor(rel, dtype=torch.float32)[None])[0].numpy(), dcom=dcom.astype(np.float32),
                                          RF=RF[j], R0=R0, com0=com_d[j], Re=Re, ce=ce, family=g["cands"][j]["family"]))
    return G, np.stack(X).astype(np.float32), Y


class Net(nn.Module):
    def __init__(self, d_in, head, h=512, depth=3):
        super().__init__(); L = [nn.Linear(d_in, h), nn.SiLU()]
        for _ in range(depth - 1):
            L += [nn.Linear(h, h), nn.SiLU()]
        self.trunk = nn.Sequential(*L); self.head = head
        self.out = nn.Linear(h, 9 + 1) if head == "term" else nn.Linear(h, 5 + 6 + 1 + 6 * 9)

    def forward(self, x):
        return self.out(self.trunk(x))


def losses(o, yb, head):
    if head == "term":
        se = ((o[:, :9] - torch.cat([yb["dcom"], yb["rel6"]], -1)) ** 2).mean(-1) * (1 - yb["lost"]); return se + Fn.binary_cross_entropy_with_logits(o[:, 9], yb["lost"], reduction="none")
    lm = Fn.cross_entropy(o[:, :5], yb["mode"], reduction="none"); lf = Fn.cross_entropy(o[:, 5:11], yb["face"], reduction="none") * (1 - yb["lost"]); ll = Fn.binary_cross_entropy_with_logits(o[:, 11], yb["lost"], reduction="none")
    sl = o[:, 12:].view(-1, 6, 9)[torch.arange(len(yb["face"])), yb["face"]]; se = ((sl - torch.cat([yb["dcom"], yb["res6"]], -1)) ** 2).mean(-1) * (1 - yb["lost"]); return lm + lf + ll + 2.0 * se


@torch.no_grad()
def prior_correct(pf, R0s, ratio):
    """Prior shift correction for flip oversampling: multiply the probability of every landing face other than the current one by `ratio`
    (= true flip odds / training-batch flip odds) and renormalise."""
    pf = pf.copy()
    for i in range(len(pf)):
        i0 = FACES.index(face_of(R0s[i])); m = np.full(6, ratio); m[i0] = 1.0; pf[i] = pf[i] * m; pf[i] /= pf[i].sum()
    return pf


def decode(outs, Y, head, prior_ratio=None):
    """outs: (M, N, D). -> per candidate: com (N, 3), R (N, 3, 3), p_lost (N,), face_prob (N, 6) or None, per-face R / com (N, 6, ...)."""
    M, N = outs.shape[:2]; RF = np.stack([y["RF"] for y in Y]); R0 = np.stack([y["R0"] for y in Y]); c0 = np.stack([y["com0"] for y in Y])
    if head == "term":
        o = outs.mean(0); Rr = so3.mean_rotation(W.rot6d_inv(outs[..., 3:9]), 0).numpy().astype(float); com = c0 + np.einsum("nij,nj->ni", RF, 0.1 * o[:, :3].numpy())
        Rw = np.einsum("nij,njk,nlk,nlm->nim", RF, Rr, RF, R0); return dict(com=com, R=Rw, p_lost=torch.sigmoid(outs[..., 9]).mean(0).numpy(), face_prob=None)
    pf = outs[..., 5:11].softmax(-1).mean(0).numpy(); pm = outs[..., :5].softmax(-1).mean(0).numpy(); sl = outs[..., 12:].view(M, N, 6, 9); res = so3.mean_rotation(W.rot6d_inv(sl[..., 3:9]), 0).numpy().astype(float); dcom = sl[..., :3].mean(0).numpy()
    Rf = np.zeros((N, 6, 3, 3)); cf = np.zeros((N, 6, 3))
    for n in range(N):
        for fi, f in enumerate(FACES):
            Rc = canon(R0[n], f); Rf[n, fi] = RF[n] @ res[n, fi] @ RF[n].T @ Rc; cf[n, fi] = c0[n] + RF[n] @ (0.1 * dcom[n, fi])
    if prior_ratio is not None:
        pf = prior_correct(pf, R0, prior_ratio)
    k = pf.argmax(-1); return dict(com=cf[np.arange(N), k], R=Rf[np.arange(N), k], p_lost=torch.sigmoid(outs[..., 11]).mean(0).numpy(), face_prob=pf, mode_prob=pm, Rf=Rf, cf=cf)


def evaluate(G, Y, P, head):
    cats = {"refine": [], "other": [], "face": []}; TP = FP = FN = 0; geod = lambda a, b: float(np.degrees((R.from_matrix(a) * R.from_matrix(b).inv()).magnitude()))
    for n, y in enumerate(Y):
        if y["lost"]:
            continue
        f0 = face_of(y["R0"]); ft = face_of(y["Re"]); fp = face_of(P["R"][n]); mv_c = 100 * np.linalg.norm(y["ce"][:2] - y["com0"][:2]); mv_r = geod(y["Re"], y["R0"])
        cat = "face" if ft != f0 else ("refine" if (mv_c < 2 and mv_r < 10) else "other"); cats[cat].append((geod(P["R"][n], y["Re"]), 100 * np.linalg.norm(P["com"][n][:2] - y["ce"][:2])))
        TP += int(fp != f0 and ft != f0); FP += int(fp != f0 and ft == f0); FN += int(fp == f0 and ft != f0)
    q = lambda v, p: float(np.percentile(v, p)) if len(v) else None
    out = {c: dict(n=len(v), rot_med=q([x[0] for x in v], 50), rot_p90=q([x[0] for x in v], 90), pos_med=q([x[1] for x in v], 50), pos_p90=q([x[1] for x in v], 90)) for c, v in cats.items()}
    out.update(flip_recall=TP / max(1, TP + FN), flip_precision=TP / max(1, TP + FP))
    # same-root ranking under the trial's true goal: expected settled goal cost (face head: expectation over landing faces)
    byg = {}
    for n, y in enumerate(Y):
        byg.setdefault(y["g"], []).append(n)
    reg, rec = [], []
    for gi, idx in byg.items():
        g = G.groups[gi]; goal = g["goal"]; fn = g["face_now"]; Re = np.stack([Y[n]["Re"] for n in idx]); ce = np.stack([Y[n]["ce"] for n in idx]); lost = np.array([Y[n]["lost"] for n in idx])
        Js = RK.cost_np(ce, Re, goal, fn, lost)
        if P.get("face_prob") is not None:
            Jp = np.array([sum(P["face_prob"][n][fi] * RK.cost_np(P["cf"][n][fi][None], P["Rf"][n][fi][None], goal, fn, np.zeros(1))[0] for fi in range(6)) + RK.LOST * P["p_lost"][n] for n in idx])
        else:
            Jp = RK.cost_np(P["com"][idx], P["R"][idx], goal, fn, P["p_lost"][idx])
        if len(idx) >= 2:
            k = int(np.argmin(Jp)); reg.append(float(Js[k] - Js.min())); rec.append(float(Js[k] <= Js.min() + 5.0))
    out.update(regret_mean=float(np.mean(reg)), regret_median=float(np.median(reg)), top1_recall=float(np.mean(rec)), n_groups=len(reg)); return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--head", default="face", choices=["term", "face"]); ap.add_argument("--out", required=True); ap.add_argument("--members", type=int, default=3); ap.add_argument("--steps", type=int, default=6000); ap.add_argument("--bs", type=int, default=256); ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--face-frac", type=float, default=0.25); ap.add_argument("--subset", type=int, default=0); ap.add_argument("--keep-face-frac", action="store_true", help="learning curve: keep the face-change oversampling with --subset"); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--cache", default="results/phase_5_5b/data/pc_cache.pt"); ap.add_argument("--train-extra", nargs="*", default=[]); a = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); out = Path(a.out); out.mkdir(parents=True, exist_ok=True); torch.manual_seed(a.seed); np.random.seed(a.seed); t_start = time.time()
    if Path(a.cache).exists():
        C = torch.load(a.cache, weights_only=False)
    else:
        Gt, Xt, Yt = build(TRAIN_SRC + a.train_extra, "train"); Gv, Xv, Yv = build(VAL_SRC, "any", keep={"T0", "T1a", "T0ext", "Full54ext"}); C = dict(Gt=Gt, Xt=Xt, Yt=Yt, Gv=Gv, Xv=Xv, Yv=Yv)
        Path(a.cache).parent.mkdir(parents=True, exist_ok=True); torch.save(C, a.cache + ".tmp"); os.replace(a.cache + ".tmp", a.cache)
    Gt, Xt, Yt, Gv, Xv, Yv = C["Gt"], C["Xt"], C["Yt"], C["Gv"], C["Xv"], C["Yv"]
    tr = np.arange(len(Yt))
    if a.subset:
        gs = sorted({y["g"] for y in Yt}, key=lambda g: hashlib.sha256(f"pc55b|{g}".encode()).hexdigest())[:a.subset]; keep = set(gs); tr = np.array([i for i, y in enumerate(Yt) if y["g"] in keep])
    mu = Xt[tr].mean(0); sd = Xt[tr].std(0).clip(1e-2); norm = lambda X: torch.as_tensor(np.clip((X - mu) / sd, -8, 8), dtype=torch.float32)
    T = lambda Y, k, dt: torch.as_tensor(np.stack([y[k] for y in Y]) if k in ("res6", "rel6", "dcom") else np.array([y[k] for y in Y]), dtype=dt)
    Ytr = [Yt[i] for i in tr]; xt = norm(Xt[tr]).to(dev); yt = {k: T(Ytr, k, torch.long if k in ("mode", "face") else torch.float32).to(dev) for k in ("mode", "face", "lost", "res6", "rel6", "dcom")}
    is_face = np.array([y["mode"] == 3 for y in Ytr]); w = np.where(is_face, a.face_frac / max(1, is_face.sum()), (1 - a.face_frac) / max(1, (~is_face).sum())) if is_face.any() and (not a.subset or a.keep_face_frac) else np.full(len(tr), 1.0 / len(tr))
    nets = [Net(xt.shape[1], a.head).to(dev) for _ in range(a.members)]; opts = [torch.optim.AdamW(n.parameters(), lr=a.lr, weight_decay=1e-4) for n in nets]; rng = np.random.default_rng(a.seed); log = []
    for step in range(a.steps):
        for n, o in zip(nets, opts):
            b = torch.as_tensor(rng.choice(len(tr), a.bs, p=w), device=dev); lr_ = a.lr * min(1.0, (step + 1) / 300) * (0.5 * (1 + np.cos(np.pi * step / a.steps)) * 0.95 + 0.05)
            for gp in o.param_groups:
                gp["lr"] = lr_
            n.train(); L = losses(n(xt[b]), {k: v[b] for k, v in yt.items()}, a.head).mean(); o.zero_grad(); L.backward(); torch.nn.utils.clip_grad_norm_(n.parameters(), 1.0); o.step()
        if step % 1000 == 0 or step == a.steps - 1:
            log.append(dict(step=step, loss=float(L))); print(json.dumps(log[-1]), flush=True)
    for n in nets:
        n.eval()
    with torch.no_grad():
        Ptr = decode(torch.stack([n(xt) for n in nets]).cpu(), Ytr, a.head); xv = norm(Xv).to(dev); Pv = decode(torch.stack([n(xv) for n in nets]).cpu(), Yv, a.head)
    res = dict(args=vars(a), n_train=len(tr), n_train_groups=len({y["g"] for y in Ytr}), n_val=len(Yv), train=evaluate(Gt, Ytr, Ptr, a.head), val=evaluate(Gv, Yv, Pv, a.head), log=log, wall_s=round(time.time() - t_start, 1),
               train_modes=np.bincount([y["mode"] for y in Ytr], minlength=5).tolist())
    torch.save(dict(nets=[n.state_dict() for n in nets], mu=mu, sd=sd, head=a.head, d_in=int(xt.shape[1]), args=vars(a)), out / "model.pt.tmp"); os.replace(out / "model.pt.tmp", out / "model.pt")
    (out / "metrics.json.tmp").write_text(json.dumps(res, indent=1)); os.replace(out / "metrics.json.tmp", out / "metrics.json"); print(json.dumps(dict(train=res["train"], val=res["val"]), indent=1))


if __name__ == "__main__":
    main()
