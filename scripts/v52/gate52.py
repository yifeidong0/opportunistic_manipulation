"""Phase 5.2 offline world-model gates (CLAUDE_INSTRUCTIONS_52 §9.4) on ONE common held-out set: by default the sealed evaluation collection
(Ours52 seed 9, results/phase_5_2/runs/eval; every admitted episode, frozen in results/phase_5_2/manifests/set52_<name>.json on first use),
identical chunks (pre-contact start, 40 ticks, chunks52 tokens) for every model. Models: ens52:<dir>[:best|last] (Ens52), nomotion (zero
displacement, identity rotation), l1:<dir> (the historical Phase 3.8 ensemble through gate41, geometry inputs retained — reproduction anchor).
Metrics (phase41/metrics41 + extras): COM and SO(3) errors at 10 / 20 / 40 ticks, landing-face recall / false-positive rate / Brier, support-face
(6-class) accuracy and macro-F1 at 40 ticks, contact-pair activity F1 (tool / table / step), same-start ranking (Spearman ρ, top-1 regret, top-1 /
top-3), ensemble spread, NLL, energy score; subsets: all, face-change, no-face, per route (table / fixture / edge / none), reached vs constructed,
lost. -> results/phase_5_2/wm/gate/<set>__<tag>.json (+ rows npz); --table writes the markdown table.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v52/gate52.py --eval-roots results/phase_5_2/runs/eval --set eval --models ens52:results/phase_5_2/wm/models/Ours52_w256 --baselines"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v41"); sys.path.insert(0, "scripts/v52")
from opportunistic_play.phase52 import chunks52 as C52, ens52 as E52
from opportunistic_play.phase41 import metrics41 as X
from opportunistic_play.models import so3
import train52 as T52

OUT = Path("results/phase_5_2/wm/gate"); MAN = Path("results/phase_5_2/manifests")


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1, default=float)); os.replace(t, f)


def heldout(D, name, splits=None, n=None, seed=0):
    f = MAN / f"set52_{name}.json"; e = D.e
    if f.exists():
        keys = {tuple(k) for k in json.loads(f.read_text())["episodes"]}; return np.array([i for i in range(D.n_ep) if (str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) in keys])
    idx = np.arange(D.n_ep) if splits is None else np.where(np.isin(e["split"], splits))[0]
    if n and len(idx) > n:
        idx = np.sort(np.random.default_rng(seed).choice(idx, n, replace=False))
    atomic(dict(name=name, n=int(len(idx)), splits=splits, episodes=[(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) for i in idx], contexts=sorted({str(c) for c in e["ctx"][idx]}), face=int(e["face"][idx].sum()), lost=int(e["lost"][idx].sum()), routes=dict(zip(*[x.tolist() for x in np.unique(D.route[idx].astype(str), return_counts=True)])), constructed=int(D.constructed[idx].sum()), time=time.strftime("%Y-%m-%d %H:%M")), f); return idx


def face_id(v):
    """6-class support face from a down vector in the object frame: argmax |component| and sign."""
    k = v.abs().argmax(-1); s = (torch.gather(v, -1, k[..., None])[..., 0] < 0).long(); return 2 * k + s


@torch.no_grad()
def predict(kind, model, D, spec, dev, batch=256):
    comS = []; RS = []; taus = []; ends = []; contact = []; B = len(spec["ep"])
    for i in range(0, B, batch):
        sp = {k: np.asarray(v)[i:i + batch] for k, v in spec.items()}; tok = T52.batch(D, sp, dev, np.random.default_rng(0), 0.0); b = len(sp["ep"])
        if kind == "ens52":
            S = model(tok)
        elif kind == "dit":
            from opportunistic_play.phase5 import dit5 as M5
            gen = torch.Generator(device=dev); gen.manual_seed(7 + i); S = M5.sample5(model, tok, M5.make_flags5(b, tok["hist_ok"], dev), n=8, steps=10, gen=gen)
        else:
            S = torch.zeros(1, b, C52.C5.N41, C52.DIMS5["fut"], device=dev); S[..., 3] = 1.0; S[..., 7] = 1.0; S[..., 75:78] = -tok["fut"][..., :1, 75:78].new_tensor(0.0); S[..., 75:78] = so3.rot6d(torch.eye(3, device=dev)[None].expand(b, 3, 3))[..., :1].new_zeros(b, 1, 3)
            S[..., 75:78] = (-tok["meta"]["R_d"][:, 2, :])[:, None, :].expand(b, C52.C5.N41, 3)                                 # no motion keeps the current support vector
        cs = []; rs = []
        for k in range(S.shape[0]):
            c_, R_ = C52.decode_future(S[k], tok["meta"]); cs.append(c_.cpu()); rs.append(R_.cpu())
        comS.append(torch.stack(cs)); RS.append(torch.stack(rs)); taus.append(tok["meta"]["tau"]); ends.append(S[..., -1, :].float().cpu()); contact.append(dict(pred=S[..., 24:75].float().cpu(), true=tok["fut"][..., 24:75].float().cpu(), sup_true=tok["fut"][..., -1, 75:78].float().cpu()))
    return torch.cat(comS, 1), torch.cat(RS, 1), np.concatenate(taus, 0), torch.cat(ends, 1), contact


def extra_metrics(RS, D, spec, st, contact):
    """Support-face 6-class accuracy / macro-F1 at 40 ticks from the predicted rotation (mean over members), contact-pair activity F1 over all anchors."""
    ct, Rt, _ = X.truth(D, spec); Rm = so3.mean_rotation(RS[:, :, -1], 0); pf = face_id(-Rm[:, 2, :]); tf = face_id(-Rt[:, -1][:, 2, :]); acc = float((pf == tf).float().mean())
    f1 = []
    for c in range(6):
        tp = float(((pf == c) & (tf == c)).sum()); fp = float(((pf == c) & (tf != c)).sum()); fn = float(((pf != c) & (tf == c)).sum())
        if tp + fp + fn > 0:
            f1.append(2 * tp / max(2 * tp + fp + fn, 1e-9))
    pred = torch.cat([c["pred"] for c in contact], 1).mean(0); true = torch.cat([c["true"] for c in contact], 0); pairs = {}
    for name, j in (("tool", 0), ("table", 1), ("step", 2)):
        pa = pred[..., 17 * j] > 0.0; ta = true[..., 17 * j] > 0.0; tp = float((pa & ta).sum()); fp = float((pa & ~ta).sum()); fn = float((~pa & ta).sum()); pairs[name] = dict(f1=2 * tp / max(2 * tp + fp + fn, 1e-9), pos_rate=float(ta.float().mean()))
    return dict(support_acc40=acc, support_macro_f1_40=float(np.mean(f1)) if f1 else None, contact_activity=pairs)


def evaluate(setname, tag, kind, path, D, ep, dev, ckname="best.pt"):
    f = OUT / f"{setname}__{tag}.json"
    if f.exists():
        return json.loads(f.read_text())
    t0 = time.time(); spec = D.fixed41(ep); res = dict(set=setname, tag=tag, kind=kind, model=str(path), n=int(len(ep)))
    if kind == "l1":
        import gate41 as G41
        wm, remap = G41.load_l1(path, D, dev); comS, RS, lost, tau, _ = G41.predict_l1(wm, D, spec, dev, remap); res["samples"] = int(wm.n_members); contact = None
    else:
        if kind == "dit":
            from opportunistic_play.phase5 import dit5 as M5
            model = M5.load(path, dev)
        else:
            model = E52.load(path, dev, name=ckname) if kind == "ens52" else None
        comS, RS, tau, _, contact = predict(kind, model, D, spec, dev)
        if model is not None:
            res["n_params"] = model.n_params(); res["extra"] = {k: model.extra.get(k) for k in ("step", "composite")}; res["ckpt"] = ckname
    st, _ = D.state_actions(spec, "cpu"); rows = X.physical(comS, RS, D, spec, tau, st); e = D.e; src = e["src"][ep]; summ = X.summarize(rows, src, rows["face_true"]); route = D.route[ep].astype(str); cons = D.constructed[ep]
    for name, sel in (("route_table", route == "table"), ("route_fixture", route == "fixture"), ("route_edge", route == "edge"), ("route_none", route == ""), ("reached", ~cons), ("constructed", cons), ("lost", e["lost"][ep] > 0.5), ("lost_face", (e["lost"][ep] > 0.5) | (rows["face_true"] > 0.5))):
        if sel.sum():
            r = {k: v[sel] for k, v in rows.items()}; summ[name] = dict(n=int(sel.sum()), rot40=float(r["rot40"].mean()), pos40=float(r["pos40"].mean()), nm_rot40=float(r["nm_rot40"].mean()), rot10=float(r["rot10"].mean()), rot20=float(r["rot20"].mean()), best=float(r["best"].mean()), spread=float(r["spread"].mean()), face_recall=float((r["face_pred"][r["face_true"] > 0.5] > 0.5).mean()) if (r["face_true"] > 0.5).any() else None, land1=float(r["land1"].mean()))
    res["summary"] = summ; res["ranking"] = X.ranking(rows, e["grp"][ep], src); res["ranking_exp"] = X.ranking(rows, e["grp"][ep], src, key="mag_p_exp")
    if contact is not None:
        res["extra_metrics"] = extra_metrics(RS, D, spec, st, contact)
    from scipy.stats import spearmanr
    res["spread_err_rho"] = float(spearmanr(rows["spread"], rows["rot40"]).correlation); res["pred_s"] = time.time() - t0; atomic(res, f); np.savez_compressed(OUT / f"{setname}__{tag}_rows.npz", **rows, ep=ep); print(f"[gate52] {setname} {tag}: {res['pred_s']:.0f} s rot40 {summ['all']['rot40']:.1f} face {summ.get('face', {}).get('rot40')}", flush=True); return res


def table(setname):
    fm = lambda x, d=1: "–" if x is None else f"{x:.{d}f}"; L = [f"| model | n | rot10 / rot20 / rot40 all (°) | rot40 face / no-face (°) | pos10 / pos40 (cm) | rot40 by route table / fixture / edge / none | rot40 reached / constructed | support acc / F1 (40) | face recall / FPR / Brier | contact F1 tool / table / step | rank ρ / regret (°) / top-1 / top-3 (groups) | spread | spread-err ρ | NLL | params | ckpt |", "|---|---:|---|---|---|---|---|---|---|---|---|---:|---:|---:|---:|---|"]
    for f in sorted(OUT.glob(f"{setname}__*.json")):
        r = json.loads(f.read_text()); s = r["summary"]; a = s["all"]; fc = s.get("face", {}); nf = s.get("noface", {}); rk = r["ranking"].get("all", {}); ex = r.get("extra_metrics", {}); ca = ex.get("contact_activity", {}); g = lambda k: s.get(k, {}).get("rot40")
        L.append(f"| {r['tag']} | {r['n']} | {fm(a['rot10'])} / {fm(a['rot20'])} / {fm(a['rot40'])} | {fm(fc.get('rot40'))} / {fm(nf.get('rot40'))} | {fm(a['pos10'])} / {fm(a['pos40'])} | {fm(g('route_table'))} / {fm(g('route_fixture'))} / {fm(g('route_edge'))} / {fm(g('route_none'))} | {fm(g('reached'))} / {fm(g('constructed'))} | {fm(ex.get('support_acc40'), 2)} / {fm(ex.get('support_macro_f1_40'), 2)} | {fm(fc.get('face_recall'), 2)} / {fm(a.get('face_fpr'), 2)} / {fm(a.get('face_brier'), 3)} | {fm(ca.get('tool', {}).get('f1'), 2)} / {fm(ca.get('table', {}).get('f1'), 2)} / {fm(ca.get('step', {}).get('f1'), 2)} | {fm(rk.get('rho'), 2)} / {fm(rk.get('regret'))} / {fm(rk.get('top1'), 2)} / {fm(rk.get('top3'), 2)} ({rk.get('groups')}) | {fm(a['spread'])} | {fm(r.get('spread_err_rho'), 2)} | {fm(a['nll'], 2)} | {r.get('n_params', r.get('samples', '–'))} | {r.get('ckpt', '–')} |")
    nm = [json.loads(f.read_text()) for f in OUT.glob(f"{setname}__nomotion.json")]
    if nm:
        a = nm[0]["summary"]["all"]; L.append(f"\nNo-motion reference: rot40 {a['nm_rot40']:.1f}° (face-change subset {nm[0]['summary'].get('face', {}).get('nm_rot40', float('nan')):.1f}°), pos40 {a['nm_pos40']:.1f} cm; n = {a['n']}.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--eval-roots", nargs="+", default=["results/phase_5_2/runs/eval"]); ap.add_argument("--set", default="eval"); ap.add_argument("--splits", nargs="*", type=int, default=None); ap.add_argument("--n", type=int, default=None); ap.add_argument("--models", nargs="*", default=[], help="kind:path[:ckpt]"); ap.add_argument("--baselines", action="store_true"); ap.add_argument("--table", action="store_true"); a = ap.parse_args()
    if a.table:
        t = table(a.set); (Path("results/phase_5_2/wm") / f"table_gate_{a.set}.md").write_text(t); print(t); return
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); D = C52.Data52(a.eval_roots); D.feat.to(dev); ep = heldout(D, a.set, a.splits, a.n); print(f"[gate52] {a.set}: {len(ep)} chunks, face {int(D.e['face'][ep].sum())}, lost {int(D.e['lost'][ep].sum())}", flush=True)
    if a.baselines:
        evaluate(a.set, "nomotion", "nomotion", "", D, ep, dev)
        try:
            import gate41 as G41
            if Path(G41.BASELINES["l1_38b"]).exists():
                evaluate(a.set, "l1_38b", "l1", G41.BASELINES["l1_38b"], D, ep, dev)
        except Exception as ex:
            print(f"[gate52] historical ensemble l1_38b failed: {type(ex).__name__}: {ex}", flush=True); atomic(dict(set=a.set, tag="l1_38b", error=f"{type(ex).__name__}: {ex}"), OUT / f"{a.set}__l1_38b_error.json")
    for m in a.models:
        parts = m.split(":"); kind, path = parts[0], parts[1]; ck = parts[2] if len(parts) > 2 else "best"; evaluate(a.set, f"{Path(path).name}_{ck}", kind, path, D, ep, dev, ckname=ck + ".pt")


if __name__ == "__main__":
    main()
