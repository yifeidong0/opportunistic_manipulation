"""Phase 5.8 offline evaluation on the held-out candidates of a data58 file (EXECUTION_58 §4), identical candidate set for every model.

L1 models (scripts/v58/l158.py):
  one-step (teacher-forced) object translation (cm) / rotation (deg) error of the next tick, next-contact-mode macro-F1 per pair, 8 x 8 next-mode
  confusion and mode-change detection for the tool pair; 40-tick free-running endpoint error (fixed horizon h = min(40, L - 1), no early stop) against
  the no-motion baseline (state frozen at the first tick); full rollout (learned end event) -> predicted post-primitive pose -> the terminal metrics below.
All models (L1 via dit57.pc_dict of the member / sample end poses; O-MLP via pc55b.decode; O-DiT via dit57.pc_dict of K DDIM samples):
  pc55b.evaluate (settled-pose error by category refine / other / face change, face-change recall / precision, same-decision ranking regret and
  top-1 recall under the trial's true goal), grid55b.ev_extra (face-change AUROC / AP), within-group Spearman correlation of predicted vs true goal
  cost, loss Brier score and 10-bin reliability table.
  python scripts/v58/eval58.py --data results/phase_5_8/data/ga58.pt --pool results/phase_5_5b/data/grid_pool.pt --models GA_L1_MLP,... --out <json>
CPU latency (one thread, 200 candidates, closed-loop sampling settings): python scripts/v58/eval58.py --latency --data ... --models ..."""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as Fn
from scipy.stats import spearmanr

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b"); sys.path.insert(0, "scripts/v57"); sys.path.insert(0, "scripts/v58")
import dit57 as D7
import grid55b as GR
import l158 as L
import pc55b as PC
import rank55 as RK
from opportunistic_play.models import so3
from opportunistic_play.phase54.model54 import rot6d_inv

MD = Path("results/phase_5_8/models"); MODE_NAMES = ("none", "impact", "sticking", "sliding", "pivoting", "rolling", "release", "unknown"); PAIRS = ("tool", "table", "rail")


def terminal_extra(G, Yv, P):
    """Spearman of predicted vs true goal cost within decision groups, loss Brier and reliability."""
    byg = {}
    for n, y in enumerate(Yv):
        byg.setdefault(y["g"], []).append(n)
    rho = []
    for gi, idx in byg.items():
        if len(idx) < 3:
            continue
        g = G.groups[gi]; Js = RK.cost_np(np.stack([Yv[n]["ce"] for n in idx]), np.stack([Yv[n]["Re"] for n in idx]), g["goal"], g["face_now"], np.array([Yv[n]["lost"] for n in idx]))
        Jp = np.array([sum(P["face_prob"][n][fi] * RK.cost_np(P["cf"][n][fi][None], P["Rf"][n][fi][None], g["goal"], g["face_now"], np.zeros(1))[0] for fi in range(6)) + RK.LOST * P["p_lost"][n] for n in idx])
        r = spearmanr(Jp, Js).correlation
        if np.isfinite(r):
            rho.append(float(r))
    y = np.array([v["lost"] for v in Yv], float); p = np.clip(np.asarray(P["p_lost"], float), 0, 1); bins = np.minimum((p * 10).astype(int), 9)
    rel = [dict(bin=b, n=int((bins == b).sum()), p_mean=float(p[bins == b].mean()), freq=float(y[bins == b].mean())) for b in range(10) if (bins == b).any()]
    return dict(spearman_mean=float(np.mean(rho)) if rho else None, spearman_median=float(np.median(rho)) if rho else None, n_groups_rho=len(rho), brier=float(np.mean((p - y) ** 2)), n_lost=int(y.sum()), reliability=rel)


def terminal_metrics(G, Yv, P):
    return dict(PC.evaluate(G, Yv, P, "face"), detect=GR.ev_extra(G, Yv, P), **terminal_extra(G, Yv, P))


def world_pose(S, RF, com0):
    """S (..., B, 30) raw frame-F states -> world COM (..., B, 3) and rotation (..., B, 3, 3)."""
    S = torch.as_tensor(S, dtype=torch.float64); RF = torch.as_tensor(RF, dtype=torch.float64); com0 = torch.as_tensor(com0, dtype=torch.float64)
    com = com0 + torch.einsum("bij,...bj->...bi", RF, 0.1 * S[..., 0:3]); Rw = RF @ rot6d_inv(S[..., 3:9]); return com.numpy(), Rw.numpy()


@torch.no_grad()
def eval_l1(tag, D, G, Yv, va, dev, samples, steps, end_rule="hazard", clamp=False, s0_mode="teacher"):
    model, B = L.load(MD / tag, dev); out = dict(tag=tag, family=B["family"], params=B["params"], train_wall_s=B["train_wall_s"], n_val=int(len(va))); t0 = time.time()
    # one-step teacher-forced
    T = L.Ticks(D, "val"); n = len(T.idx); errs_t, errs_r, mp, mt = [], [], [], []
    for a in range(0, n, 8192):
        sl = slice(a, min(n, a + 8192)); s = torch.as_tensor(T.S0[sl], device=dev); m = Fn.one_hot(torch.as_tensor(T.M0[sl], device=dev), L.NMODE).float(); e = T.eid[sl]
        act = L.action_feats(torch.as_tensor(T.A_nom[e], device=dev), torch.as_tensor(T.nom[e], device=dev), torch.as_tensor(T.tau[sl], device=dev)); c = torch.as_tensor(T.C[e], device=dev)
        if B["family"] == "mlp":
            d, ml, _, _ = model.step(s, m, act, c); d = d.mean(0); ml = torch.softmax(ml, -1).mean(0)
        else:
            d, ml, _, _ = model.step(s, m, act, c, samples=1, steps=4, gen=torch.Generator(device=dev).manual_seed(0)); d = d[0]; ml = torch.softmax(ml[0], -1)
        y = torch.as_tensor(T.Y[sl], device=dev); errs_t.append((10 * (d[:, 0:3] - y[:, 0:3]).norm(dim=1)).cpu()); errs_r.append(torch.rad2deg(so3.log(so3.exp(d[:, 3:6]) @ so3.exp(y[:, 3:6]).transpose(-1, -2)).norm(dim=1)).cpu())
        mp.append(ml.argmax(-1).cpu()); mt.append(torch.as_tensor(T.M1[sl]))
    et, er = torch.cat(errs_t).numpy(), torch.cat(errs_r).numpy(); mp, mt = torch.cat(mp).numpy(), torch.cat(mt).numpy(); m0 = T.M0
    nm_t = 10 * np.linalg.norm(T.Y[:, 0:3], axis=1); nm_r = np.degrees(np.linalg.norm(T.Y[:, 3:6], axis=1))
    out["one_step"] = dict(n=int(n), trans_cm_mean=float(et.mean()), trans_cm_p90=float(np.percentile(et, 90)), rot_deg_mean=float(er.mean()), rot_deg_p90=float(np.percentile(er, 90)), nomotion_trans_cm_mean=float(nm_t.mean()), nomotion_rot_deg_mean=float(nm_r.mean()))
    modes = {}
    for p, nm in enumerate(PAIRS):
        cm = np.zeros((L.NMODE, L.NMODE), int); np.add.at(cm, (mt[:, p], mp[:, p]), 1); f1 = []
        for k in range(L.NMODE):
            tp_, fp_, fn_ = cm[k, k], cm[:, k].sum() - cm[k, k], cm[k, :].sum() - cm[k, k]
            if cm[k, :].sum() > 0:
                f1.append(2 * tp_ / max(1, 2 * tp_ + fp_ + fn_))
        ch = m0[:, p] != mt[:, p]; modes[nm] = dict(macro_f1=float(np.mean(f1)), accuracy=float(np.trace(cm) / cm.sum()), confusion=cm.tolist(), n_changes=int(ch.sum()), change_detect_recall=float(np.mean(mp[ch, p] != m0[ch, p])) if ch.any() else None,
                                                    change_correct=float(np.mean(mp[ch, p] == mt[ch, p])) if ch.any() else None, persist_baseline_macro_f1=None)
    out["modes"] = modes
    # 40-tick free-running endpoint and full rollout
    s0, m0e = L.initial_state(D, va); A = torch.as_tensor(D["A_nom"][va]); nom = torch.as_tensor(D["nominal"][va]); C = torch.as_tensor(D["C"][va]); Ln = D["length"][va]
    if s0_mode.startswith("plan"):                                                               # plan | plan_m0teacher (diagnostic) | teacher_m0prior (diagnostic)
        sp, mp_ = L.plan_state(C, L.m0_prior_of(D)); s0 = sp; m0e = m0e if s0_mode == "plan_m0teacher" else mp_
    elif s0_mode == "teacher_m0prior":
        m0e = L.plan_state(C, L.m0_prior_of(D))[1]
    out["s0"] = s0_mode
    E40_t, E40_r, N40_t, N40_r, ends, pls, nts = [], [], [], [], [], [], []
    for a in range(0, len(va), 512):
        sl = slice(a, min(len(va), a + 512)); args = [x[sl].to(dev) for x in (s0, m0e, A, nom, C)]
        o = L.rollout(model, *args, h_max=40, samples=samples, steps=steps, seed=0, end_th=2.0, record=True, clamp=clamp); Sq = o["S_seq"].mean(0).cpu().numpy()      # (B, 40, 30) member / sample mean
        h = np.minimum(40, Ln[sl] - 1); idx = D["start"][va[sl]] + h; St = D["S"][idx]; Sp = Sq[np.arange(len(h)), h - 1]; S0 = s0[sl].numpy()
        rot = lambda A_, B_: np.degrees(np.linalg.norm(so3.log(rot6d_inv(torch.as_tensor(A_[:, 3:9])) @ rot6d_inv(torch.as_tensor(B_[:, 3:9])).transpose(-1, -2)).numpy(), axis=1))
        E40_t.append(10 * np.linalg.norm(Sp[:, 0:3] - St[:, 0:3], axis=1)); E40_r.append(rot(Sp, St)); N40_t.append(10 * np.linalg.norm(S0[:, 0:3] - St[:, 0:3], axis=1)); N40_r.append(rot(S0, St))
        o = L.rollout(model, *args, samples=samples, steps=steps, seed=0, end_rule=end_rule, clamp=clamp); nts.append(o["n_ticks"].float().mean(0).cpu()); ends.append(o["S_end"].cpu()); pls.append(o["p_lost"].cpu())
    c = lambda v: np.concatenate(v)
    out["free40"] = dict(trans_cm_mean=float(c(E40_t).mean()), trans_cm_median=float(np.median(c(E40_t))), rot_deg_mean=float(c(E40_r).mean()), rot_deg_median=float(np.median(c(E40_r))),
                         nomotion_trans_cm_mean=float(c(N40_t).mean()), nomotion_rot_deg_mean=float(c(N40_r).mean()), samples=samples, steps=steps)
    nt = torch.cat(nts).numpy(); out["duration"] = dict(end_rule=end_rule, clamp=clamp, pred_ticks_median=float(np.median(nt)), true_ticks_median=float(np.median(Ln - 1)), ratio_median=float(np.median(nt / np.maximum(1, Ln - 1))), hit_cap=float(np.mean(nt >= L.H_MAX)))
    Se = torch.cat(ends, 1); pl = torch.cat(pls, 1).max(0).values.numpy(); com, Rw = world_pose(Se, D["RF"][va], D["com0"][va])
    P = D7.pc_dict(com, D7.proj_so3(Rw), pl); out["terminal"] = terminal_metrics(G, Yv, P); out["eval_wall_s"] = round(time.time() - t0, 1); return out


@torch.no_grad()
def eval_o(tag, X, G, Yv, va_pool, dev):
    p = MD / tag; t0 = time.time()
    M = torch.load(p / "model.pt", weights_only=False, map_location="cpu")
    if "nets" in M:
        nets = [PC.Net(M["d_in"], "face", h=M["h"], depth=M["depth"]) for _ in M["nets"]]
        for n_, sd in zip(nets, M["nets"]):
            n_.load_state_dict(sd); n_.eval()
        xn = torch.as_tensor(np.clip((X[va_pool] - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32); P = PC.decode(torch.stack([n_(xn) for n_ in nets]), Yv, "face"); fam = "o_mlp"; params = sum(q.numel() for q in nets[0].parameters()) * len(nets)
    else:
        model, M = D7.load_model(p, dev); xn = torch.as_tensor(np.clip((X[va_pool] - M["mu"]) / M["sd"], -8, 8), dtype=torch.float32).to(dev); pl = D7.p_lost(model, xn).cpu().numpy()
        ys = D7.sample(model, xn, K=8, steps=10, seed=0); com, Rm = D7.decode_samples(ys, Yv, M["y_mu"], M["y_sd"]); P = D7.pc_dict(com, Rm, pl); fam = "o_dit"; params = M["params"]
    return dict(tag=tag, family=fam, params=int(params), n_val=len(Yv), terminal=terminal_metrics(G, Yv, P), eval_wall_s=round(time.time() - t0, 1))


def latency(a):
    torch.set_num_threads(1); D = torch.load(a.data, weights_only=False); ep = np.arange(200) % len(D["length"]); res = {}
    s0, m0 = L.initial_state(D, ep); args = (s0, m0, torch.as_tensor(D["A_nom"][ep]), torch.as_tensor(D["nominal"][ep]), torch.as_tensor(D["C"][ep]))
    for tag in a.models.split(","):
        if not (MD / tag / "model.pt").exists() or "family" not in torch.load(MD / tag / "model.pt", weights_only=False, map_location="cpu"):
            continue
        model, B = L.load(MD / tag, "cpu"); t = time.time(); o = L.rollout(model, *args, samples=1, steps=2, seed=0); res[tag] = dict(rollout_200_s=round(time.time() - t, 2), mean_ticks=float(o["n_ticks"].float().mean()), samples=1, steps=2)
    print(json.dumps(res, indent=1)); Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--pool", default="results/phase_5_5b/data/grid_pool.pt"); ap.add_argument("--models", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=4); ap.add_argument("--steps", type=int, default=4); ap.add_argument("--latency", action="store_true")
    ap.add_argument("--end-rule", default="hazard", choices=["hazard", "cum"]); ap.add_argument("--clamp", action="store_true"); ap.add_argument("--s0", default="teacher", choices=["teacher", "plan", "plan_m0teacher", "teacher_m0prior"]); a = ap.parse_args()
    if a.latency:
        latency(a); sys.exit(0)
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); D = torch.load(a.data, weights_only=False); P = torch.load(a.pool, weights_only=False)
    va = np.where(D["split"] == "val")[0]; va_pool = D["pool"][va]; Yv = [P["Y"][i] for i in va_pool]; res = {}
    outp = Path(a.out); res = json.loads(outp.read_text()) if outp.exists() else {}
    for tag in a.models.split(","):
        key = tag + ("" if a.end_rule == "hazard" and not a.clamp else f"@{a.end_rule}" + ("+clamp" if a.clamp else "")) + ("" if a.s0 == "teacher" else "+" + a.s0)
        if key in res:
            continue
        M = torch.load(MD / tag / "model.pt", weights_only=False, map_location="cpu")
        res[key] = eval_l1(tag, D, P["G"], Yv, va, dev, a.samples, a.steps, a.end_rule, a.clamp, a.s0) if "family" in M and M["family"] in ("mlp", "dit") else eval_o(tag, P["X"], P["G"], Yv, va_pool, dev)
        outp.parent.mkdir(parents=True, exist_ok=True); tmp = outp.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1, default=float)); os.replace(tmp, outp); print(key, "done", res[key].get("eval_wall_s"), flush=True)
    print("EVAL58_DONE")
