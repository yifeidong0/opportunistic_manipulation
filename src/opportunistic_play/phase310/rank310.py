"""Phase 3.10 macro-model adaptation on counterfactual candidate sets (CF310) with an optional ranking-consistency loss (PLAN_310 §C).
The model is the Phase 3.8/3.9 geometry-conditioned macro model (macro38.Macro38: explicit object / tool / fixture point features, primitive
parameters, start state -> distribution over the primitive's physical outcome under the deployed executor). It keeps its architecture and
normalisation; it is fine-tuned from the anchor's checkpoint on CF310 rows (corrected geometry, the planner's own candidate pools):
  * physical loss (both variants): the original per-member Gaussian NLL on the 27 outcome targets + endpoint cross-entropy + flag BCE;
  * ranking consistency (variant 'rank'): within each counterfactual group (same start state, same candidate pool), costs of the PREDICTED
    settled poses must order candidates like the costs of the MEASURED settled poses. Costs are normalised pose distances to a goal,
    c = mask_R * geodesic(R, R_g) / tol_deg + mask_p * |p_xy - p_g| / tol_m, for the collection goal and two hindsight goals per group
    (the measured settled pose of a random member). Pairwise logistic loss over pairs whose measured costs differ by > margin. It acts on
    the physical prediction only; there is no success head and no learned score.
Batches are whole groups (identical batching for both variants); member bootstrap over root trials; validation = trials with
sha256(id) % 5 == 0 (held-out roots, never trained on)."""
from __future__ import annotations

import hashlib, json, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn

from opportunistic_play.models import so3
from opportunistic_play.phase38.macro38 import N_EP

AUXB = dict(qg=(0, 4), pg=(4, 6), mR=6, mp=7, tol_deg=8, tol_m=9, p0=(10, 13), q0=(13, 17))


def load_cf(root="results/phase_3_10/data/cf310"):
    """All CF310 job outputs -> dict of arrays + per-row asset / tool names and trial ids."""
    X, Y, FL, EP, FAM, G, E, A, asset, tool, trial = [], [], [], [], [], [], [], [], [], [], []
    for f in sorted(Path(root).glob("*.json")):
        meta = json.loads(f.read_text())
        if meta.get("status") != "ok" or not (f.with_suffix(".npz")).exists():
            continue
        z = np.load(f.with_suffix(".npz")); n = len(z["X"])
        if n == 0:
            continue
        X.append(z["X"]); Y.append(z["Y"]); FL.append(z["FL"]); EP.append(z["EP"]); FAM.append(z["FAM"]); G.append(z["grp"]); E.append(z["e38"]); A.append(z["aux"])
        asset += [meta["phys"]["obj"]["name"]] * n; tool += [meta["tool"]] * n; trial += [meta["id"]] * n
    D = dict(X=np.concatenate(X), Y=np.concatenate(Y), FL=np.concatenate(FL), EP=np.concatenate(EP), FAM=np.concatenate(FAM), grp=np.concatenate(G), e38=np.concatenate(E), aux=np.concatenate(A), asset=np.array(asset), tool=np.array(tool), trial=np.array(trial))
    D["split"] = np.array(["val" if int(hashlib.sha256(t.encode()).hexdigest()[:8], 16) % 5 == 0 else "train" for t in D["trial"]]); return D


def _quat_xyzw_to_R(q):
    x, y, z, w = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    return torch.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)


def settled_pose(R0, p0, y):
    """R0 (B,3,3) start rotation, p0 (B,3) start position, y (...,B,27) outcome targets in the start object frame -> settled R (...,B,3,3), p (...,B,3)."""
    R2 = R0 @ so3.exp(y[..., 6:9]); p2 = p0 + torch.einsum("bij,...bj->...bi", R0, y[..., 9:12]); return R2, p2


def pose_cost(R2, p2, Rg, pg, mR, mp, tdeg, tm):
    ang = torch.rad2deg(so3.geodesic(R2, Rg)); dp = torch.linalg.norm(p2[..., :2] - pg, dim=-1); return mR * ang / tdeg + mp * dp / tm


def rank_loss(mu_den, Ytrue, X, aux, groups, rng, n_hind=2, margin=0.15, tau=0.3):
    """mu_den (M,B,27) denormalised member predictions; groups: list of index arrays into the batch. Returns mean pairwise logistic loss and pair count."""
    dev = mu_den.device; B = mu_den.shape[1]; R0 = torch.as_tensor(X[:, 0:9].reshape(B, 3, 3), device=dev, dtype=torch.float32); A = torch.as_tensor(aux, device=dev, dtype=torch.float32); p0 = A[:, 10:13]
    Rt, pt = settled_pose(R0, p0, torch.as_tensor(Ytrue, device=dev, dtype=torch.float32)); Rp, pp = settled_pose(R0, p0, mu_den)
    losses = []; n_pairs = 0
    for g in groups:
        gi = torch.as_tensor(g, device=dev)
        goals = []
        if float(A[g[0], 6] + A[g[0], 7]) > 0:
            goals.append((_quat_xyzw_to_R(A[g[0]:g[0] + 1, 0:4])[0], A[g[0], 4:6], A[g[0], 6], A[g[0], 7]))
        for j in rng.choice(len(g), size=min(n_hind, len(g)), replace=False):
            goals.append((Rt[g[j]], pt[g[j], :2], torch.tensor(1.0, device=dev), torch.tensor(1.0, device=dev)))
        tdeg = A[g[0], 8].clamp_min(1.0); tm = A[g[0], 9].clamp_min(0.005)
        for Rg, pg, mR, mp in goals:
            ct = pose_cost(Rt[gi], pt[gi], Rg[None], pg[None], mR, mp, tdeg, tm); cp = pose_cost(Rp[:, gi], pp[:, gi], Rg[None, None], pg[None, None], mR, mp, tdeg, tm)     # (n,), (M,n)
            d = ct[:, None] - ct[None, :]; sel = d < -margin                                              # i better than j by more than the margin
            if sel.any():
                diff = (cp[:, :, None] - cp[:, None, :])[:, sel]; losses.append(Fn.softplus(diff / tau).mean()); n_pairs += int(sel.sum())
    return (torch.stack(losses).mean() if losses else mu_den.sum() * 0.0), n_pairs


def finetune(model, D, oid, tid, variant="ft", epochs=30, groups_per_batch=16, lr=3e-4, seed=0, lam=1.0, log=print):
    """Fine-tune Macro38 `model` in place on the CF310 rows with split == 'train'. variant: 'ft' (physical loss) or 'rank' (+ lam x ranking loss)."""
    rng = np.random.default_rng(seed); torch.manual_seed(seed); dev = model.feat.dev; M = model.cfg["M"]
    tr = np.where(D["split"] == "train")[0]; gnames, ginv = np.unique(D["grp"][tr], return_inverse=True); G = [tr[ginv == k] for k in range(len(gnames))]
    trials = np.unique(D["trial"][tr]); boot = np.stack([np.bincount(rng.choice(len(trials), len(trials)), minlength=len(trials)) for _ in range(M)]).astype(np.float32); tix = {t: k for k, t in enumerate(trials)}
    Wrow = np.zeros((M, len(D["X"])), np.float32); rt = np.array([tix.get(t, -1) for t in D["trial"]])
    Wrow[:, rt >= 0] = boot[:, rt[rt >= 0]]
    Yn = np.clip((D["Y"] - model.norm["y_mu"]) / model.norm["y_sd"], -6, 6).astype(np.float32); ysd = torch.as_tensor(model.norm["y_sd"], device=dev, dtype=torch.float32); ymu = torch.as_tensor(model.norm["y_mu"], device=dev, dtype=torch.float32)
    opt = torch.optim.Adam(model.net.parameters(), lr=lr); n_it = epochs * max(1, len(G) // groups_per_batch); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, n_it); t0 = time.time(); hist = []
    for ep in range(epochs):
        order = rng.permutation(len(G)); tot = dict(L=0.0, phys=0.0, rank=0.0, pairs=0, nb=0); model.net.train()
        for b in range(0, len(order), groups_per_batch):
            gs = [G[k] for k in order[b:b + groups_per_batch]]; idx = np.concatenate(gs); off = np.cumsum([0] + [len(g) for g in gs])[:-1]; loc = [np.arange(o, o + len(g)) for o, g in zip(off, gs)]
            mu, lv, lg, fl = model.forward(D["X"][idx], oid[idx], tid[idx]); y = torch.as_tensor(Yn[idx], device=dev)[None].expand(M, -1, -1); w = torch.as_tensor(Wrow[:, idx], device=dev)
            nll = (0.5 * ((mu - y) ** 2 * torch.exp(-lv) + lv)).mean(-1); ce = Fn.cross_entropy(lg.reshape(-1, N_EP), torch.as_tensor(D["EP"][idx], device=dev)[None].expand(M, -1).reshape(-1), reduction="none").reshape(M, -1)
            bce = Fn.binary_cross_entropy_with_logits(fl, torch.as_tensor(D["FL"][idx], device=dev)[None].expand(M, -1, -1), reduction="none").mean(-1)
            Lp = ((nll + 0.5 * ce + 0.5 * bce) * w).sum() / w.sum().clamp_min(1.0); L = Lp; Lr = torch.tensor(0.0); npairs = 0
            if variant == "rank":
                Lr, npairs = rank_loss(mu * ysd + ymu, D["Y"][idx], D["X"][idx], D["aux"][idx], loc, rng); L = Lp + lam * Lr
            opt.zero_grad(set_to_none=True); L.backward(); torch.nn.utils.clip_grad_norm_(model.net.parameters(), 5.0); opt.step(); sch.step()
            tot["L"] += float(L); tot["phys"] += float(Lp); tot["rank"] += float(Lr); tot["pairs"] += npairs; tot["nb"] += 1
        rec = dict(epoch=ep, loss=tot["L"] / max(tot["nb"], 1), phys=tot["phys"] / max(tot["nb"], 1), rank=tot["rank"] / max(tot["nb"], 1), pairs=tot["pairs"], t=round(time.time() - t0, 1)); hist.append(rec); log(json.dumps(rec))
    model.log = list(model.log) + [dict(finetune=variant, **h) for h in hist]; return hist


@torch.no_grad()
def group_metrics(P, D, idx, com_free=True):
    """Same-state decision metrics on the groups of rows idx. Predicted score per candidate = predicted pose cost under the collection goal
    + 30/scale x predicted failure probability (as the deployed selection); measured score from the measured outcome. Returns top-1 regret
    (measured score of the predicted best - measured best, in e38 units), top-1 / top-2 recall of the measured best, Spearman, n_groups."""
    from scipy.stats import spearmanr
    from opportunistic_play.phase38.prims38 import ENDPOINTS
    fail = [ENDPOINTS.index(e) for e in ("lost", "safety", "aborted", "timeout", "no_contact") if e in ENDPOINTS]
    mu = P["mu"].mean(0); ep = P["ep"].mean(0) if P.get("ep") is not None else None; B = len(idx)
    R0 = torch.as_tensor(D["X"][idx, 0:9].reshape(B, 3, 3), dtype=torch.float32); A = torch.as_tensor(D["aux"][idx], dtype=torch.float32); p0 = A[:, 10:13]
    Rp, pp = settled_pose(R0, p0, torch.as_tensor(mu, dtype=torch.float32)); Rg = _quat_xyzw_to_R(A[:, 0:4]); tdeg = A[:, 8].clamp_min(1.0); tm = A[:, 9].clamp_min(0.005)
    e38 = lambda R_, p_: A[:, 6].numpy() * torch.rad2deg(so3.geodesic(R_, Rg)).numpy() + A[:, 7].numpy() * 600.0 * torch.linalg.norm(p_[:, :2] - A[:, 4:6], dim=-1).numpy()
    # measured score from the measured settled pose with the same (object-origin) formula as the prediction, so both sides are comparable
    Rt, pt = settled_pose(R0, p0, torch.as_tensor(D["Y"][idx], dtype=torch.float32))
    risk_p = ep[:, fail].sum(1) if ep is not None else np.zeros(B); sp = e38(Rp, pp) + 30.0 * risk_p; meas = e38(Rt, pt) + 30.0 * np.isin(D["EP"][idx], fail)
    out = dict(regret=[], top1=[], top2=[], rho=[]); g = D["grp"][idx]
    for u_ in np.unique(g):
        ii = np.where(g == u_)[0]
        if len(ii) < 3 or meas[ii].std() < 1.0:
            continue
        b = ii[np.argmin(meas[ii])]; pick = ii[np.argmin(sp[ii])]; top2 = ii[np.argsort(sp[ii])[:2]]
        out.setdefault("rand", []).append(float(meas[ii].mean() - meas[b])); out["regret"].append(float(meas[pick] - meas[b])); out["top1"].append(float(pick == b)); out["top2"].append(float(b in top2)); r = spearmanr(sp[ii], meas[ii]).correlation
        if np.isfinite(r):
            out["rho"].append(float(r))
    return dict(n_groups=len(out["regret"]), regret=float(np.mean(out["regret"])) if out["regret"] else None, regret_median=float(np.median(out["regret"])) if out["regret"] else None, top1=float(np.mean(out["top1"])) if out["top1"] else None, top2=float(np.mean(out["top2"])) if out["top2"] else None, random_regret=float(np.mean(out["rand"])) if out.get("rand") else None, rho=float(np.mean(out["rho"])) if out["rho"] else None, regret_list=out["regret"])
