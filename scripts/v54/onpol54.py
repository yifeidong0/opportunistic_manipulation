"""Phase 5.4 prediction / ranking evaluation (CLAUDE_INSTRUCTIONS_54 §14–15; PLAN_54 §5).
  onpol  frozen on-policy candidate sets: every decision of a recorded development panel (mpc54 --rank-all --record; default the Base54
         panels on roots 100–123 of the three tasks) is replayed through each predictor with the PLANNING-TIME inputs the controller saw
         (state tensors, history, nominal commands, descriptor, candidate parameters). Ground truth = the simulated outcome of every candidate
         from the same snapshot (settled end and 40-tick window end) and its true stage cost. Metrics: settled-end rotation / position error of
         the outcome the predictor uses for selection (all candidates; face-change candidates = true settled support face differs from the
         face at the decision; no-face), Spearman ρ between predicted and true stage cost per decision, top-1 regret (true cost of the predicted
         best − true minimum), top-1 / top-3 recall, predicted vs true loss (Brier), spread–error ρ.
  sealed terminal (settled-end) metrics on the sealed offline set (results/phase_5_4/runs/eval): Phase 5.4 models with a terminal head use it;
         window models are scored with their 40-tick prediction as the settled-end estimate (the mismatch A2 addresses).
  PYTHONPATH=src python scripts/v54/onpol54.py --models ens52:results/phase_5_4/wm/models/Base54 p54:results/phase_5_4/wm/models/A2_term --out results/phase_5_4/eval"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R
from scipy.stats import spearmanr

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import scene54 as S54
import mpc54 as MP
from opportunistic_play.common import geodesic_deg
from opportunistic_play.objects import ObjectModel

PANELS = ["results/phase_5_4/mpc/dev24/reorient/Base54", "results/phase_5_4/mpc/dev24/reposition/Base54", "results/phase_5_4/mpc/dev24/repose/Base54"]


def load_ctx():
    P5 = MP.P5; P38 = MP.P38; spec = None
    sysd = P5.ASSETS["systems"]["B"]; split = json.loads(P38.P31.split_file().read_text()); grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]
    import argparse as _a
    ns = _a.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=5290, pool=30, k=8, decisions=10, settle=14, scene_limit=900, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P5.Collector5(ns, split, grasp, "B"); obj = ObjectModel.from_spec(C.spec); F = MP.C312.feature_builder(); oid = F.add_object(C.spec.get("name"), obj); F._stack(); com_b = np.asarray(F.O["com"][oid], np.float32)
    sc = C.scene5(0); bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; return obj, bx, com_b


def decisions(panels):
    """Yield (root json, decision dict, npz arrays of that decision) for every recorded decision with a simulated pool."""
    for pdir in map(Path, panels):
        for f in sorted(pdir.glob("root_*.json")):
            res = json.loads(f.read_text())
            if res.get("status") != "DONE" or not res.get("record"):
                continue
            z = dict(np.load(pdir / res["record"], allow_pickle=True))
            for dec in res["decisions"]:
                k = f"d{dec['decision']}/valid"
                if k in z:
                    yield res, dec, {kk.split("/", 1)[1]: v for kk, v in z.items() if kk.startswith(f"d{dec['decision']}/")}


def eval_onpol(pred, panels, obj, bx, com_b, max_dec=None):
    rows = []; groups = []; t0 = time.time(); n = 0
    for res, dec, z in decisions(panels):
        valid = list(map(int, z["valid"])); ok = z["ok"].astype(bool); K = len(valid)
        if K < 2 or ok.sum() < 2:
            continue
        g = res["goal"]; goal = dict(kind=g["kind"], Rg=R.from_quat(np.asarray(g["q_wxyz"])[[1, 2, 3, 0]]), xy=np.asarray(g["xy"], float), scored_pos=g["scored_pos"], needs_face=g["needs_face"], face=g["face"])
        st = {k[3:]: torch.as_tensor(v) for k, v in z.items() if k.startswith("st_")}; hraw = {k[2:]: torch.as_tensor(v) for k, v in z.items() if k.startswith("h_")} or None
        cands = [dict(dec["cands"][i]["u"]) for i in valid]
        for c, i in zip(cands, valid):
            c["route"] = dec["cands"][i]["route"]; c["stage"] = dec["cands"][i]["stage"]
        m = dict(p=z["m_p"], q=z["m_q"], v=z["m_v"], w=z["m_w"], tcp_p=z["tcp_p"], tcp_q=z["tcp_q"]); dnow = dict(dec["d_now"]); edge_y = float(MP.P311.EDGE_Y)
        ctx = dict(st=st, A=torch.as_tensor(z["A_nom"]), hraw=hraw, edge_y=edge_y, desc=z["desc"], cands=cands, m=m, obj=obj, bx=bx, com_b=com_b, nominal=z["nominal"].astype(bool), dnow=dnow, goal=goal)
        if getattr(pred, "needs_nominal", True) and not ctx["nominal"].all():
            sel = ctx["nominal"]
        else:
            sel = np.ones(K, bool)
        P = pred(ctx); Rm = np.asarray(st["cR"][0].numpy()); com_now = np.asarray(st["com"][0].numpy()); fnow = dec["face_now"]
        J, parts = MP.stage_cost54(cands, com_now, P["com"], P["R"], P["p_lost"], goal, dnow, dec["route"], dec["need_prep"], bx, edge_y, fnow)
        if "modes" in P:
            pm = P["modes"]["prob"]; Jm = np.stack([MP.stage_cost54(cands, com_now, P["modes"]["com"][:, k], P["modes"]["R"][:, k], np.zeros(K), goal, dnow, dec["route"], dec["need_prep"], bx, edge_y, fnow)[0] for k in range(pm.shape[1])], 1); J = (pm * Jm).sum(1) + MP.COST54["lost"] * P["p_lost"]
        Jt = z["J_stage"].astype(float); Jt_all = Jt; m_ = ok & sel & np.isfinite(Jt)
        for j in range(K):
            if not ok[j]:
                continue
            fe = MP.face_of(z["end_R"][j]); rot = float(geodesic_deg(R.from_matrix(P["R"][j]), R.from_matrix(z["end_R"][j]))); pos = 100 * float(np.linalg.norm(P["com"][j][:2] - z["end_com"][j][:2]))
            pf = MP.face_of(P["R"][j]); pface = float(P["modes"]["prob"][j, 3]) if "modes" in P else (float(P["mode_prob"][j, 3]) if "mode_prob" in P else float(pf != fnow)); rows.append(dict(task=res["task"], root=res["root"], d=dec["decision"], fam=cands[j]["family"], face=bool(fe != fnow), pred_face=bool(pf != fnow), p_face=pface, pred_face_ok=bool(pf == fe), face_true=fe, face_pred=pf, face_now=fnow, Jp=float(J[j]) if np.isfinite(J[j]) else None, Jt=float(Jt_all[j]) if np.isfinite(Jt_all[j]) else None, mode_p=(P["modes"]["prob"][j].round(4).tolist() if "modes" in P else None), rot=rot, pos=pos, lost_t=float(z["lost"][j]), lost_p=float(P["p_lost"][j]), spread=float(P["spread"][j]), rot_win_true_vs_end=float(geodesic_deg(R.from_matrix(z["win_R"][j]), R.from_matrix(z["end_R"][j])))))
        if m_.sum() >= 2:
            Jp = np.where(m_, J, np.inf); Jt_ = np.where(m_, Jt, np.inf); b = int(np.argmin(Jp)); bt = int(np.argmin(Jt_)); order = np.argsort(Jp)
            rho = spearmanr(J[m_], Jt[m_]).correlation if m_.sum() >= 3 else np.nan
            groups.append(dict(task=res["task"], root=res["root"], d=dec["decision"], n=int(m_.sum()), regret=float(Jt[b] - Jt[bt]), top1=bool(b == bt), top3=bool(bt in order[:3]), rho=float(rho) if np.isfinite(rho) else None, useful=bool(Jt[bt] < dec["J_now"]["J"] - 5.0)))
        n += 1
        if max_dec and n >= max_dec:
            break
    return rows, groups, time.time() - t0


def summarize(rows, groups):
    def agg(rs):
        if not rs:
            return None
        return dict(n=len(rs), rot=float(np.mean([r["rot"] for r in rs])), rot_med=float(np.median([r["rot"] for r in rs])), pos=float(np.mean([r["pos"] for r in rs])), brier=float(np.mean([(r["lost_p"] - r["lost_t"]) ** 2 for r in rs])))
    out = dict(all=agg(rows), face=agg([r for r in rows if r["face"]]), noface=agg([r for r in rows if not r["face"]]))
    for t in ("reorient", "reposition", "repose"):
        out[f"face_{t}"] = agg([r for r in rows if r["face"] and r["task"] == t])
    if rows:
        from sklearn.metrics import roc_auc_score
        y = np.array([r["face"] for r in rows]); p = np.array([r["p_face"] for r in rows]); pr = np.array([r["pred_face"] for r in rows])
        out["flip"] = dict(n_true=int(y.sum()), recall=float(pr[y].mean()) if y.any() else None, fpr=float(pr[~y].mean()) if (~y).any() else None, auroc=float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else None, landing_face_acc=float(np.mean([r["pred_face_ok"] for r in rows if r["face"]])) if y.any() else None)
        out["spread_err_rho"] = float(spearmanr([r["spread"] for r in rows], [r["rot"] for r in rows]).correlation)
    def gagg(gs):
        if not gs:
            return None
        rh = [g["rho"] for g in gs if g["rho"] is not None]; return dict(n=len(gs), regret=float(np.mean([g["regret"] for g in gs])), regret_med=float(np.median([g["regret"] for g in gs])), top1=float(np.mean([g["top1"] for g in gs])), top3=float(np.mean([g["top3"] for g in gs])), rho=float(np.mean(rh)) if rh else None)
    out["rank"] = gagg(groups); out["rank_useful"] = gagg([g for g in groups if g["useful"]])
    for t in ("reorient", "reposition", "repose"):
        out[f"rank_{t}"] = gagg([g for g in groups if g["task"] == t])
    return out


def eval_sealed(specs, out, redo=False, dev="cpu"):
    """Settled-end metrics on the frozen sealed set (results/phase_5_4/manifests/set52_eval.json) for Ens54 models: terminal head if present, else the
    40-tick window prediction as the settled-end estimate."""
    import train54 as T54
    from opportunistic_play.phase54 import model54 as W
    from opportunistic_play.models import so3
    D = W.Data54(["results/phase_5_4/runs/eval"]); man = json.loads(Path("results/phase_5_4/manifests/set52_eval.json").read_text()); keys = {tuple(k) for k in man["episodes"]}
    ep = np.array([i for i in range(D.n_ep) if (str(D.e["ctx"][i]), int(D.e["scene"][i]), int(D.e["traj"][i])) in keys]); spec = D.fixed41(ep); res_all = {}
    for s in specs:
        path = s.split(":", 1)[1]; tag = Path(path).name; f = Path(out) / f"sealed_term__{tag}.json"
        if f.exists() and not redo:
            res_all[tag] = json.loads(f.read_text()); continue
        m = W.load(path, dev); rng = np.random.default_rng(1); rot = []; pos = []; fa = []; lb = []; mp = []; mt = []
        with torch.no_grad():
            for i in range(0, len(ep), 256):
                sp = {k: np.asarray(v)[i:i + 256] for k, v in spec.items()}; tok = T54.batch(D, sp, dev, rng, 0.0); meta = tok["meta"]; tt = tok["term"].float()
                tr = W.decode_term(torch.cat([tt[:, :12], torch.zeros(tt.shape[0], 10, device=tt.device)], -1), meta)
                if m.cfg["head"] == "tick":
                    from opportunistic_play.phase5 import chunks5 as C5
                    S = m(tok)["fut"].float(); cs = []; rs = []
                    for k in range(S.shape[0]):
                        c_, R_ = C5.decode_future(S[k], meta); cs.append(c_[:, -1]); rs.append(R_[:, -1])
                    Rp = so3.mean_rotation(torch.stack(rs), 0); cp = torch.stack(cs).mean(0); pl = (S[:, :, -1, 79] > 0).float().mean(0); face_p = None
                else:
                    pr = T54.term_predict(m, tok); Rp = pr["R"]; cp = pr["com"]; pl = pr["p_lost"]; face_p = pr["face"].argmax(-1)
                rot.append(torch.rad2deg(so3.geodesic(Rp, tr["R"]))); pos.append(100 * (cp[:, :2] - tr["com"][:, :2]).norm(dim=-1)); lb.append((pl - tt[:, 12]) ** 2)
                fp = W.face_id((-Rp[:, 2, :]).numpy()) if face_p is None else face_p.numpy(); fa.append(torch.as_tensor(fp == tok["face_end"].numpy()).float())
                mp.append(torch.rad2deg(so3.geodesic(Rp, meta["R_d"]))); mt.append(torch.rad2deg(so3.geodesic(tr["R"], meta["R_d"])))
        rot = torch.cat(rot).numpy(); pos = torch.cat(pos).numpy(); fa = torch.cat(fa).numpy(); lb = torch.cat(lb).numpy(); mp = torch.cat(mp).numpy(); mt = torch.cat(mt).numpy(); face = D.mode[ep] == 3; grp = D.e["grp"][ep]; regs = []
        for g in np.unique(grp):
            idx = np.where(grp == g)[0]
            if len(idx) >= 3 and np.ptp(mt[idx]) > 1.0:
                regs.append(float(mt[idx].max() - mt[idx][int(np.argmax(mp[idx]))]))
        r = dict(model=s, n=int(len(ep)), n_face=int(face.sum()), rot_all=float(rot.mean()), rot_face=float(rot[face].mean()) if face.any() else None, rot_noface=float(rot[~face].mean()), pos_all=float(pos.mean()), face_acc=float(fa.mean()), lost_brier=float(lb.mean()), regret_mag=float(np.mean(regs)) if regs else None, n_groups=len(regs), head=m.cfg["head"])
        tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(r, indent=1)); os.replace(tmp, f); res_all[tag] = r; print(f"[sealed] {tag}: {r}", flush=True)
    return res_all


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", nargs="+", required=True); ap.add_argument("--panels", nargs="*", default=PANELS); ap.add_argument("--set", default="onpol_base54"); ap.add_argument("--out", default="results/phase_5_4/eval"); ap.add_argument("--max-dec", type=int, default=0); ap.add_argument("--redo", action="store_true"); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.set == "sealed":
        eval_sealed(a.models, out, a.redo); return
    obj, bx, com_b = load_ctx()
    for spec in a.models:
        tag = spec.split(":", 1)[1].rstrip("/").split("/")[-1] + ("" if spec.count(":") < 2 else "_" + spec.rsplit(":", 1)[1].replace(".pt", "")); f = out / f"{a.set}__{tag}.json"
        if f.exists() and not a.redo:
            print("skip", f); continue
        pred = MP.load_predictor(spec); rows, groups, wall = eval_onpol(pred, a.panels, obj, bx, com_b, a.max_dec or None); s = summarize(rows, groups); s.update(model=spec, set=a.set, panels=a.panels, wall_s=wall, horizon=getattr(pred, "horizon", "window"))
        tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, f); np.savez_compressed(out / f"{a.set}__{tag}_rows.npz", rows=np.array(json.dumps(rows)), groups=np.array(json.dumps(groups)))
        print(f"[onpol54] {tag}: n {s['all']['n'] if s['all'] else 0} rot {s['all']['rot'] if s['all'] else None} face {s['face']['rot'] if s['face'] else None} regret {s['rank']['regret'] if s['rank'] else None} top1 {s['rank']['top1'] if s['rank'] else None} ({wall:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
