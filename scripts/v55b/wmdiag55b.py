"""Phase 5.5b WM diagnosis on matched candidates (PLAN_55b H1, H3, H4, H7).
A candidate is matched when it exists both as a recorded decision-group candidate (mpc55 --record: the PLANNING-TIME inputs the MPC used:
decision state, intended pre-contact tool pose, dry-run nominal commands, decision history) and as a branch episode of the same simulation
(branch store: the realized trajectory, from which the trainer builds its tokens: realized tool pose at the acquisition tick, realized
feedback-adjusted commands from that tick, history masked at the decision tick).
Token variants (same candidate parameters, descriptor and primitive tokens):
  PP  planning state + nominal commands               (what the MPC feeds at decision time)
  PR  planning state + realized commands               (swap the action block only)
  RP  realized state / tool pose + nominal commands    (swap the state block only)
  RR  realized state + realized commands, planning history
  TR  the trainer's own tokens (Data54.build54 of the episode: realized state, realized commands, masked history)
Checks: H1 label round trip (trainer target -> decode -> episode end; recorded group end vs episode end), errors modulo the block's
symmetries; H4 oracle mode (mixture component of the true physical mode) and best-of components; H7 error by primitive family.
  OPLAY_DEVICE=cpu PYTHONPATH=src python scripts/v55b/wmdiag55b.py --stores results/phase_5_5/data/branches/T1rec_reorient ... --groups results/phase_5_5/data/t1 --tag T1rec --out results/phase_5_5b/analysis/diag_T1rec"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
import torch
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v54")
import rank55 as RK
from opportunistic_play.phase54 import model54 as W
from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5
from opportunistic_play.models import so3

MODES = ("none", "planar", "yaw", "face", "lost")


def geod(Ra, Rb):
    return np.degrees((R.from_matrix(np.asarray(Ra, float)) * R.from_matrix(np.asarray(Rb, float)).inv()).magnitude())


def tok_build(st, A, hraw, desc, cands, nominal, dev="cpu"):
    K = len(cands); tok = C5.build_tokens5(st, A, np.full(K, W.H41), hraw, np.full(K, -0.22), dev); tok = M5.prepare5(tok, dev); tok["desc"] = torch.as_tensor(np.asarray(desc, np.float32))
    for k in ("ctx", "hist", "appr", "act"):
        tok[k] = tok[k].clamp(-8.0, 8.0)
    meta = tok["meta"]; raw = torch.as_tensor(np.stack([W.prim_raw(u, 0.0, False, bool(n)) for u, n in zip(cands, nominal)])); tok["prim"] = W.prim_tokens(raw, meta["R_d"], meta["RF"]).clamp(-8, 8); tok["nominal"] = torch.as_tensor(np.asarray(nominal, bool))
    return tok


@torch.no_grad()
def predict_all(model, tok):
    """-> dict(com (B,3), R (B,3,3) used for selection, p_lost (B,), comps: list of (com, R) for every member x mode, mode_prob (B, 5) or None)."""
    P = model(tok); meta = tok["meta"]
    if model.cfg["head"] == "mix":
        pm = P["mode"].float().softmax(-1); dt = W.decode_term(P["term_m"].float(), dict(RF=meta["RF"][:, None], com_d=meta["com_d"][:, None], R_d=meta["R_d"][:, None]))
        com = (pm[..., None] * dt["com"]).sum(2).mean(0); k = pm.mean(0).argmax(-1); Rm = so3.mean_rotation(dt["R"][:, torch.arange(len(k)), k], 0)
        return dict(com=com.numpy(), R=Rm.numpy(), p_lost=(pm * dt["p_lost"]).sum(-1).mean(0).numpy(), modeR=so3.mean_rotation(dt["R"], 0).numpy(), modecom=dt["com"].mean(0).numpy(), allR=dt["R"].numpy(), mode_prob=pm.mean(0).numpy())
    dt = W.decode_term(P["term"].float(), meta)
    return dict(com=dt["com"].mean(0).numpy(), R=so3.mean_rotation(dt["R"], 0).numpy(), p_lost=dt["p_lost"].mean(0).numpy(), modeR=None, modecom=None, allR=dt["R"].numpy()[:, :, None], mode_prob=None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--stores", nargs="+", required=True); ap.add_argument("--groups", nargs="+", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--models", nargs="+", default=["Full54=results/phase_5_4/wm/models/F_hybrid_term_A1", "Bnew_all=results/phase_5_5/wm/models/Bnew_all", "Bcomb2_all=results/phase_5_5/wm/models/Bcomb2_all", "Bfinal=results/phase_5_5/wm/models/Bfinal"]); ap.add_argument("--out", required=True); ap.add_argument("--max", type=int, default=4000); a = ap.parse_args()
    out_dir = Path(a.out).parent; out_dir.mkdir(parents=True, exist_ok=True); link = Path(f"results/phase_5_5b/data/links_{a.tag}"); link.mkdir(parents=True, exist_ok=True)
    for s_ in a.stores:
        dst = link / Path(s_).name
        if not dst.exists():
            os.symlink(os.path.abspath(s_), dst)
    G = RK.Groups(a.groups, 0, split="any", max_groups=100000); G.groups = [g for g in G.groups if g["tag"] == a.tag]; gidx = {}
    for gi, g in enumerate(G.groups):
        for j, ci in enumerate(g["valid"]):
            gidx[(g["task"], int(g["root"]), int(g["d"]), int(ci))] = (gi, j)
    D = W.Data54([str(link)], need_geom=True); e = D.e; recmap = {}
    for s_ in a.stores:
        ctx = Path(s_).name; task = ctx.split("_")[-1]
        for f in sorted(Path(s_).glob("rec_*.json")):
            si = int(f.stem.split("_")[1])
            for r in json.loads(f.read_text()):
                if r.get("traj") is not None and r.get("mpc") and r["mpc"].get("cand") is not None:
                    recmap[(ctx, si, int(r["traj"]))] = (r["mpc"]["task"], int(r["mpc"]["root"]), int(r["mpc"]["decision"]), int(r["mpc"]["cand"]), r["family"])
    pairs = []
    for i in range(D.n_ep):
        k = recmap.get((str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])))
        if k and (k[0], k[1], k[2], k[3]) in gidx:
            gi, j = gidx[(k[0], k[1], k[2], k[3])]
            if G.groups[gi]["ok"][j]:
                pairs.append((i, gi, j, k[4]))
    pairs = pairs[:a.max]; print(f"[diag55b] {len(pairs)} matched candidates ({D.n_ep} episodes, {len(G.groups)} groups)", flush=True)
    models = {x.split("=")[0]: W.load(x.split("=")[1], "cpu", "best.pt") for x in a.models}; rows = []
    by_group = {}
    for i, gi, j, fam in pairs:
        by_group.setdefault(gi, []).append((i, j, fam))
    for gi, lst in by_group.items():
        g = G.groups[gi]; eps = np.array([x[0] for x in lst]); js = np.array([x[1] for x in lst]); B = len(eps)
        spec = D.fixed41(eps); st_r, A_r = D.state_actions(spec, "cpu"); trtok = D.build54(spec, "cpu", with_future=True)
        for k in ("ctx", "hist", "appr", "act", "prim", "geom"):
            if trtok.get(k) is not None:
                trtok[k] = trtok[k].clamp(-8.0, 8.0)
        st_p = {k: torch.as_tensor(v[js]) for k, v in g["st"].items()}; A_p = torch.as_tensor(g["A"][js]); hr = {k: torch.as_tensor(v[js]) for k, v in g["hraw"].items()} if g["hraw"] else None
        st_r2 = {k: st_r[k].float() for k in ("com", "cR", "cv", "cw", "tp", "tR", "tv", "tw", "fix")}; cands = [g["cands"][x] for x in js]; nom = g["nominal"][js]; desc = g["desc"][js]
        V = dict(PP=tok_build(st_p, A_p, hr, desc, cands, nom), PR=tok_build(st_p, A_r.float(), hr, desc, cands, nom), RP=tok_build(st_r2, A_p, hr, desc, cands, nom), RR=tok_build(st_r2, A_r.float(), hr, desc, cands, nom), TR=trtok,
                 PH=tok_build(st_p, A_p, None, desc, cands, nom), RH=tok_build(st_r2, A_r.float(), None, desc, cands, nom))
        trd = dict(trtok); trd["desc"] = torch.as_tensor(np.asarray(desc, np.float32)); V["TRd"] = trd
        trp = dict(trtok); trp["prim"] = V["PP"]["prim"]; V["TRp"] = trp
        # ground truth: recorded group end and the episode's settled end
        Rg_end = g["end_R"][js].astype(float); cg_end = g["end_com"][js].astype(float); last = torch.as_tensor(e["off"][eps] + e["T"][eps] - 1); Re_end = D.s["cR"][last].numpy().astype(float); ce_end = D.s["com"][last].numpy().astype(float)
        t = trtok["term"].float(); dec_t = W.decode_term(torch.cat([t[:, :12], torch.zeros(B, 1), t[:, 13:16] * 0, torch.zeros(B, 6)], -1), trtok["meta"])
        R0 = st_p["cR"].numpy().astype(float); c0 = st_p["com"].numpy().astype(float); f0 = [RK.face_of(x) for x in R0]
        for b in range(B):
            mode = int(D.mode[eps[b]]); fe = RK.face_of(Rg_end[b]); mv_c = 100 * np.linalg.norm(cg_end[b][:2] - c0[b][:2]); mv_r = geod(Rg_end[b], R0[b])
            cat = "lost" if bool(g["lost"][js[b]]) else ("face" if fe != f0[b] else ("refine" if (mv_c < 2.0 and mv_r < 10.0) else "other"))
            row = dict(true_q=R.from_matrix(Rg_end[b]).as_quat().round(6).tolist(), R0_q=R.from_matrix(R0[b]).as_quat().round(6).tolist(), group=gi, root=int(g["root"]), d=int(g["d"]), task=g["task"], family=lst[b][2], mode=MODES[mode], cat=cat, true_rot_motion=float(mv_r), true_pos_motion_cm=float(mv_c),
                       audit_episode_vs_group_deg=float(geod(Re_end[b], Rg_end[b])), audit_episode_vs_group_cm=float(100 * np.linalg.norm(ce_end[b] - cg_end[b])),
                       audit_target_roundtrip_deg=float(geod(dec_t["R"][b].numpy(), Re_end[b])), audit_target_roundtrip_cm=float(100 * np.linalg.norm(dec_t["com"][b].numpy() - ce_end[b])),
                       tok_dist={k: float(torch.linalg.norm(torch.cat([V["PP"][kk][b].flatten() - V[k][kk][b].flatten() for kk in ("ctx", "act")])).item()) for k in ("PR", "RP", "RR", "TR")}, desc_dist=float(np.linalg.norm(np.asarray(desc[b], float) - trtok["desc"][b].numpy())), prim_dist=float(torch.linalg.norm(V["PP"]["prim"][b] - trtok["prim"][b]).item()), hist_ok_plan=float(hr["ok"][b].float().mean().item()) if hr else 0.0)
            rows.append(row)
        for mn, m in models.items():
            for vn, tk in V.items():
                pr = predict_all(m, tk)
                for b in range(B):
                    rr = rows[len(rows) - B + b]; rr.setdefault("pred", {}).setdefault(mn, {})[vn] = dict(q=R.from_matrix(np.asarray(pr["R"][b], float)).as_quat().round(6).tolist(), rot=float(geod(pr["R"][b], Rg_end[b])), pos=float(100 * np.linalg.norm(pr["com"][b][:2] - cg_end[b][:2])), face=RK.face_of(pr["R"][b]), p_lost=float(pr["p_lost"][b]))
                    if vn == "PP":
                        if pr["modeR"] is not None:
                            mi = MODES.index(rr["mode"]); rr["pred"][mn]["oracle_mode"] = dict(rot=float(geod(pr["modeR"][b, mi], Rg_end[b])), pos=float(100 * np.linalg.norm(pr["modecom"][b, mi][:2] - cg_end[b][:2])), p_true_mode=float(pr["mode_prob"][b, mi]))
                        allR = pr["allR"][:, b].reshape(-1, 3, 3); rr["pred"][mn]["best_of"] = float(min(geod(x, Rg_end[b]) for x in allR))
        print(f"[diag55b] groups {len(set(r['group'] for r in rows))} rows {len(rows)}", flush=True)
    tmp = Path(a.out + ".json.tmp"); tmp.write_text(json.dumps(dict(tag=a.tag, n=len(rows), rows=rows))); os.replace(tmp, a.out + ".json"); print("done", len(rows), flush=True)


if __name__ == "__main__":
    main()
