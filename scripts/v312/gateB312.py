"""Phase 3.12 Gate B: offline physical prediction and same-start ranking on held-out lineages, identical chunks for every model.
Held-out chunk set (fixed seed): up to --n episodes of split val / ctx_holdout per source (3.8 pool, 3.11 play), natural chunk definition
(context = decision state, start = pre-contact tick, horizon = record end), plus every held-out support-change episode (cap --nface).
Models: L1 ensembles (wm28.load_any; rolled from the same context state with the recorded tick actions, members = particles), deterministic
Transformer and DiTs (dit312.load; N samples, future mask). Metrics (PLAN_312 §8 Gate B): endpoint rotation / position error of the
sample (member) mean, closest sample, spread; support-change Brier and recall; landing-face recall (sample's body-frame down vector within
30 deg of the recorded) at 1 and at N; rotation-magnitude Gaussian NLL over samples; same-start sibling groups (>= 3 branches, measured
rotation magnitudes not all equal): Spearman rho, top-1 regret, recall of the measured-best branch in the predicted top-1 / top-3; wall time.
Data note: l1_38b (roots F + Fd) and l1_38b_all (whole 3.8 pool) were trained on all 3.8 roots including this gate's 3.8 val lineages and
never saw 3.11 play; the Phase 3.12 models never saw any held-out lineage. Results -> results/phase_3_12/analysis/gateB/<tag>.json (atomic).
  PYTHONPATH=src OMP_NUM_THREADS=4 python scripts/v312/gateB312.py --model results/phase_3_12/models/dit_s0 --tag dit_s0 [--n 1500 --nface 600 --samples 8]
  PYTHONPATH=src OMP_NUM_THREADS=4 python scripts/v312/gateB312.py --model results/phase_3_8/models/l1_38b --tag l1_38b --kind l1"""
import argparse, json, os, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from scipy.stats import spearmanr

sys.path.insert(0, "src")
from opportunistic_play.phase312 import chunks312 as C, dit312 as M
from opportunistic_play.models import so3

OUT = Path("results/phase_3_12/analysis/gateB")


def atomic(obj, f):
    f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


def heldout_set(D, n, nface, seed=0, n_groups=150):
    """Per source: up to n random held-out episodes, up to nface held-out support-change episodes, and ALL members of up to n_groups held-out
    same-start sibling groups (>= 3 branches, measured rotation magnitudes not all equal) so that the ranking metric has complete groups."""
    rng = np.random.default_rng(seed); e = D.e; sel = []
    for src in (0, 1):
        ho = (e["split"] > 0) & (e["src"] == src); pool = np.where(ho)[0]; sel.append(rng.choice(pool, min(n, len(pool)), replace=False))
        fp = np.where(ho & e["face"])[0]; sel.append(rng.choice(fp, min(nface, len(fp)), replace=False))
        idx = np.where(ho)[0]; order = np.argsort(e["grp"][idx], kind="stable"); gs = e["grp"][idx][order]; cuts = np.flatnonzero(np.diff(gs)) + 1; members = np.split(idx[order], cuts)
        cand = [m for m in members if len(m) >= 3 and np.ptp(e["theta"][m]) > 1.0]
        for k in rng.choice(len(cand), min(n_groups, len(cand)), replace=False) if cand else []:
            sel.append(cand[k])
    ep = np.unique(np.concatenate(sel)); return D.fixed(ep)


@torch.no_grad()
def predict_l1(wm, D, spec, dev):
    """L1 chunk rollout: anchors of each member (M, B, 8, 3) / (M, B, 8, 3, 3)."""
    st, A = D.state_actions(spec, dev); B = st["com"].shape[0]; Mm = wm.n_members; Hc = np.asarray(spec["Hc"]); Hmax = int(Hc.max()); tau = np.ceil(np.arange(1, C.N_ANCH + 1)[None, :] * Hc[:, None] / C.N_ANCH).astype(int); tau = np.minimum(tau, Hmax)
    fx = st["fix"]; st = dict(st); st["fix"] = fx if wm.cfg.get("kind") == "wm31" else fx                      # (B, 1, 8) boxes with yaw: accepted by _prep_core
    s = {k: v[None].expand(Mm, *v.shape).reshape(Mm * B, *v.shape[1:]).clone() for k, v in st.items()}; wm.net.eval(); wm.freeze_rel = True
    com = torch.zeros(Mm, B, C.N_ANCH, 3); Rr = torch.zeros(Mm, B, C.N_ANCH, 3, 3); hit = torch.as_tensor(tau) - 1
    for h in range(Hmax):
        s, y = wm.step_members(s, A[:, h].repeat(Mm, 1), hard=True); m_ = (hit == h)
        if m_.any():
            c_ = s["com"].reshape(Mm, B, 3); R_ = s["cR"].reshape(Mm, B, 3, 3); b_, k_ = np.where(m_.numpy()); com[:, b_, k_] = c_[:, b_].cpu(); Rr[:, b_, k_] = R_[:, b_].cpu()
    return com, Rr


@torch.no_grad()
def predict_dit(model, D, spec, dev, n_samp, steps):
    tok = D.build(spec, dev); B = len(spec["ep"]); flags = M.make_flags(B, "future", tok["hist_ok"], dev); tp = M.prepare(tok, "future", None, dev); gen = torch.Generator(device=dev); gen.manual_seed(7)
    S = M.sample(model, tp, flags, "future", n=n_samp, steps=steps, gen=gen)["fut"]; com = []; Rr = []
    for i in range(S.shape[0]):
        c_, R_ = C.decode_future(S[i], tok["meta"]); com.append(c_.cpu()); Rr.append(R_.cpu())
    lost = ((S[..., C.FUT["lost"][0]] > 0).float().mean(0)).max(-1).values.cpu(); tokp = S[..., C.FUT["tok"][0]:C.FUT["tok"][1]].reshape(S.shape[0], B, C.N_ANCH, 3, 17).cpu()
    return torch.stack(com), torch.stack(Rr), lost, tokp


def contact_metrics(tokp, D, spec):
    """Predicted vs recorded contact tokens at anchors 1..7 (robot / table / fixture pairs): active-flag accuracy and contact-mode recall where the pair is active (DiT only)."""
    e = D.e; ep = spec["ep"]; off = e["off"][ep]; T = e["T"][ep]; t0 = spec["t0"]; Hc = spec["Hc"]; tau = np.ceil(np.arange(1, C.N_ANCH + 1)[None, :] * Hc[:, None] / C.N_ANCH).astype(int)
    ab = t0[:, None] + tau; j = np.where(ab >= (T - 1)[:, None], (off + T - 1)[:, None], off[:, None] + ab); tt = D.s["tok"][torch.as_tensor(j)]                     # (B, 8, 3, 17) recorded
    act_p = ((tokp[..., 0] + 1) / 2).mean(0) > 0.5; act_t = tt[..., 0] > 0.5; mode_p = ((tokp[..., 7:15] + 1) / 2).mean(0).argmax(-1); mode_t = tt[..., 7:15].argmax(-1)
    out = {}
    for pi, name in enumerate(("robot", "table", "fixture")):
        a = act_p[:, :7, pi]; t_ = act_t[:, :7, pi]; m = t_
        out[name] = dict(active_acc=float((a == t_).float().mean()), active_recall=float((a[t_]).float().mean()) if t_.any() else None, active_rate_true=float(t_.float().mean()), mode_recall=float((mode_p[:, :7, pi][m] == mode_t[:, :7, pi][m]).float().mean()) if m.any() else None)
    return out


def metrics(com, Rr, D, spec, lost_p=None):
    """com (N, B, 8, 3), Rr (N, B, 8, 3, 3) predictions vs the record; per-chunk rows + summary."""
    e = D.e; ep = spec["ep"]; B = len(ep); st, _ = D.state_actions(spec, "cpu"); off = e["off"][ep]; T = e["T"][ep]; t0 = spec["t0"]; last = off + T - 1
    Rt = D.s["cR"][torch.as_tensor(last)]; ct = D.s["com"][torch.as_tensor(last)]; R0 = st["cR"]; c0 = st["com"]; N = com.shape[0]
    Rm = so3.mean_rotation(Rr[:, :, -1], 0); cm = com[:, :, -1].mean(0)
    rot = torch.rad2deg(so3.geodesic(Rm, Rt)); pos = 100 * (cm - ct).norm(dim=-1); nm_rot = torch.rad2deg(so3.geodesic(R0, Rt)); nm_pos = 100 * (c0 - ct).norm(dim=-1)
    e_all = torch.rad2deg(so3.geodesic(Rr[:, :, -1], Rt[None])); best = e_all.min(0).values; spread = torch.rad2deg(so3.geodesic(Rr[:, :, -1], Rm[None].expand_as(Rr[:, :, -1]))).mean(0)
    d0 = -R0[:, 2, :]; dt_ = -Rt[:, 2, :]; dk = -Rr[:, :, -1, 2, :]; face_true = (d0 * dt_).sum(-1) < np.cos(np.radians(30)); face_pred = ((d0[None] * dk).sum(-1) < np.cos(np.radians(30))).float().mean(0)
    land_hit = (dk * dt_[None]).sum(-1) > np.cos(np.radians(30)); land1 = land_hit.float().mean(0); landN = land_hit.any(0).float()
    mag_p = torch.rad2deg(so3.geodesic(Rr[:, :, -1], R0[None].expand_as(Rr[:, :, -1]))); mag_t = nm_rot; mu = mag_p.mean(0); sd = mag_p.std(0, unbiased=False).clamp_min(5.0) if N > 1 else torch.full_like(mu, 15.0)
    nll = 0.5 * ((mag_t - mu) / sd) ** 2 + torch.log(sd) + 0.5 * np.log(2 * np.pi)
    rows = dict(rot=rot, pos=pos, nm_rot=nm_rot, nm_pos=nm_pos, best=best, spread=spread, face_true=face_true.float(), face_pred=face_pred, land1=land1, landN=landN, mag_p=mu, mag_t=mag_t, nll=nll)
    rows = {k: v.numpy() for k, v in rows.items()}; rows["lost_p"] = lost_p.numpy() if lost_p is not None else np.zeros(B); rows["lost_true"] = e["lost"][ep].astype(float)
    return rows


def summarize(rows, D, spec):
    e = D.e; ep = spec["ep"]; src = e["src"][ep]; face = rows["face_true"] > 0.5; out = {}
    for name, sel in (("all", np.ones(len(ep), bool)), ("ho38", src == 0), ("ho311", src == 1), ("ho38_face", (src == 0) & face), ("ho311_face", (src == 1) & face), ("ho38_noface", (src == 0) & ~face), ("ho311_noface", (src == 1) & ~face)):
        if sel.sum() == 0:
            continue
        r = {k: v[sel] for k, v in rows.items()}
        out[name] = dict(n=int(sel.sum()), rot_mean=float(r["rot"].mean()), rot_median=float(np.median(r["rot"])), pos_cm=float(r["pos"].mean()), nm_rot_mean=float(r["nm_rot"].mean()), nm_rot_median=float(np.median(r["nm_rot"])), nm_pos_cm=float(r["nm_pos"].mean()), best_rot=float(r["best"].mean()), spread=float(r["spread"].mean()),
                         face_brier=float(((r["face_pred"] - r["face_true"]) ** 2).mean()), face_recall=float((r["face_pred"][r["face_true"] > 0.5] > 0.5).mean()) if (r["face_true"] > 0.5).any() else None, face_fpr=float((r["face_pred"][r["face_true"] < 0.5] > 0.5).mean()) if (r["face_true"] < 0.5).any() else None,
                         land1=float(r["land1"].mean()), landN=float(r["landN"].mean()), nll=float(r["nll"].mean()), lost_brier=float(((r["lost_p"] - r["lost_true"]) ** 2).mean()))
    # same-start sibling ranking
    grp = e["grp"][ep]; by = defaultdict(list)
    for i, g in enumerate(grp):
        by[g].append(i)
    rk = dict(ho38=[], ho311=[])
    for g, idx in by.items():
        if len(idx) < 3:
            continue
        mt = rows["mag_t"][idx]; mp = rows["mag_p"][idx]
        if np.ptp(mt) < 1e-3:
            continue
        rho = spearmanr(mp, mt).correlation; ib = int(np.argmax(mt)); ip = int(np.argmax(mp)); regret = float(mt[ib] - mt[ip]); top3 = ib in set(np.argsort(-mp)[:3].tolist())
        rk["ho38" if src[idx[0]] == 0 else "ho311"].append((0.0 if np.isnan(rho) else float(rho), regret, float(ip == ib), float(top3), len(idx)))
    for k, v in rk.items():
        if v:
            a = np.array(v); out[f"rank_{k}"] = dict(groups=len(v), rho=float(a[:, 0].mean()), regret=float(a[:, 1].mean()), top1=float(a[:, 2].mean()), top3=float(a[:, 3].mean()), mean_size=float(a[:, 4].mean()))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--kind", default="dit", choices=["dit", "l1"]); ap.add_argument("--n", type=int, default=1500); ap.add_argument("--nface", type=int, default=600)
    ap.add_argument("--samples", type=int, default=8); ap.add_argument("--steps", type=int, default=10); ap.add_argument("--batch", type=int, default=256); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--no311", action="store_true"); a = ap.parse_args()
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); t_ = time.time(); roots = C.ROOTS38 + ([] if a.no311 else C.ROOTS311); D = C.Data312(roots); D.feat.to(dev); spec = heldout_set(D, a.n, a.nface, a.seed); B = len(spec["ep"]); print(f"held-out chunks {B}, load {time.time() - t_:.0f} s", flush=True)
    if a.kind == "l1":
        from opportunistic_play.models.wm28 import load_any
        wm = load_any(a.model); wm.to(dev); D_ids = D.feat
        for key, obj in D.objs.items():                                                            # the model's own tables for every held-out object / tool
            wm.add_object(key, obj)
        for eid in D.feat.tool_ids:
            wm.add_tool(eid)
        wm._stack(); remap_o = np.array([wm.obj_ids[k] for k in D.feat.obj_ids]); remap_t = np.array([wm.tool_ids[k] for k in D.feat.tool_ids]); model = None
    else:
        model = M.load(a.model, dev); wm = None
    com = []; Rr = []; lost = []; toks = []; t1 = time.time()
    for i in range(0, B, a.batch):
        sp = {k: v[i:i + a.batch] for k, v in spec.items()}
        if a.kind == "l1":
            oid_save = D.e["oid"].copy(); tid_save = D.e["tid"].copy(); D.e["oid"] = remap_o[D.e["oid"]]; D.e["tid"] = remap_t[D.e["tid"]]
            try:
                c_, R_ = predict_l1(wm, D, sp, dev)
            finally:
                D.e["oid"] = oid_save; D.e["tid"] = tid_save
            com.append(c_); Rr.append(R_); lost.append(torch.zeros(len(sp["ep"])))
        else:
            c_, R_, l_, tp_ = predict_dit(model, D, sp, dev, a.samples, a.steps); com.append(c_); Rr.append(R_); lost.append(l_); toks.append(tp_)
        print(f"  {i + len(sp['ep'])} / {B}  {time.time() - t1:.0f} s", flush=True)
    com = torch.cat(com, 1); Rr = torch.cat(Rr, 1); lost = torch.cat(lost); rows = metrics(com, Rr, D, spec, lost); summ = summarize(rows, D, spec)
    if toks:
        summ["contact"] = contact_metrics(torch.cat(toks, 1), D, spec)
    res = dict(model=a.model, tag=a.tag, kind=a.kind, n=B, samples=(a.samples if a.kind == "dit" else int(wm.n_members)), steps=a.steps, pred_s=time.time() - t1, seed=a.seed, episodes=[dict(ctx=str(D.e["ctx"][i]), scene=int(D.e["scene"][i]), traj=int(D.e["traj"][i])) for i in spec["ep"][:5]], summary=summ)
    atomic(res, OUT / f"{a.tag}.json"); np.savez_compressed(OUT / f"{a.tag}_rows.npz", **rows, ep=spec["ep"]); print(json.dumps(summ, indent=0)[:3000], flush=True)


if __name__ == "__main__":
    main()
