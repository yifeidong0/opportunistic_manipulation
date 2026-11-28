"""Phase 5 offline comparison on one track (PLAN_5 §6.3, 5.18–5.20): identical held-out chunks for every model. Sets (frozen on first use in
results/phase_5/manifests/set5_<track>_<name>.json): dev = held-out val lineages of the development roots (chunks41 rule: lineage hash % 5)
+ all members of their same-start sibling groups; confirm = a separate collection (--confirm-roots), opened only for the frozen comparison.
Models: dit5 (predicted futures, N samples), ens5 (members), nomotion, and the historical ensemble l1_38b through gate41's rollout (it keeps
its geometry inputs; reported as the reproduction anchor, not a same-input control). Metrics = phase41/metrics41 (SO(3) error at 10 / 20 / 40
ticks, support-change split, closest sample, spread, landing face, NLL, same-start ρ / regret / top-1 / top-3) + the distribution score
(energy score over the normalised object end state across samples). -> results/phase_5/analysis/gate/<track>_<set>__<tag>.json; table via --table.
  PYTHONPATH=src OPLAY_DEVICE=cuda python scripts/v5/gate5.py --track B --roots results/phase_5/5.12/B results/phase_5/5.01/B --set dev --models dit:results/phase_5/5.19/B/dit_s0 ens:results/phase_5/5.18/B/ens_s0 --baselines"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v41")
from opportunistic_play.phase5 import chunks5 as C5, dit5 as M5, ens5 as E5
from opportunistic_play.phase41 import metrics41 as X
import gate41 as G41

OUT = Path("results/phase_5/analysis/gate"); MAN = Path("results/phase_5/manifests"); CLAMP = 8.0


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


def heldout(D, track, name, n=512, groups=64, seed=0, splits=(1,)):
    f = MAN / f"set5_{track}_{name}.json"; e = D.e
    if f.exists():
        keys = {tuple(k) for k in json.loads(f.read_text())["episodes"]}; idx = np.array([i for i in range(D.n_ep) if (str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) in keys]); return idx
    rng = np.random.default_rng(seed); ho = np.isin(e["split"], splits); pool = np.where(ho)[0]; sel = [rng.choice(pool, min(n, len(pool)), replace=False)]
    order = np.argsort(e["grp"][pool], kind="stable"); gs = e["grp"][pool][order]; cuts = np.flatnonzero(np.diff(gs)) + 1; members = np.split(pool[order], cuts); cand = [m for m in members if len(m) >= 3 and np.ptp(e["theta"][m]) > 1.0]; rng.shuffle(cand)
    for m in cand[:groups]:
        sel.append(m)
    idx = np.unique(np.concatenate(sel)); atomic(dict(track=track, name=name, n=int(len(idx)), seed=seed, splits=list(splits), episodes=[(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) for i in idx]), f); return idx


def tokens(D, spec, dev):
    tok = D.build5(spec, dev); tok = M5.prepare5(tok, dev)
    for k in ("ctx", "hist", "appr", "act", "fut"):
        tok[k] = tok[k].clamp(-CLAMP, CLAMP)
    return tok


@torch.no_grad()
def predict(kind, model, D, spec, dev, n_samp, steps, batch=128):
    comS = []; RS = []; taus = []; ends = []; B = len(spec["ep"])
    for i in range(0, B, batch):
        G41.thermal_wait(); sp = {k: np.asarray(v)[i:i + batch] for k, v in spec.items()}; tok = tokens(D, sp, dev); b = len(sp["ep"]); gen = torch.Generator(device=dev); gen.manual_seed(7 + i)
        if kind == "dit":
            S = M5.sample5(model, tok, M5.make_flags5(b, tok["hist_ok"], dev), n=n_samp, steps=steps, gen=gen)
        elif kind == "ens":
            S = model(tok)
        else:
            S = torch.zeros(1, b, C5.N41, C5.DIMS5["fut"], device=dev); S[..., 3] = 1.0; S[..., 7] = 1.0                                   # no motion: zero displacement, identity rot6d
        cs = []; rs = []
        for k in range(S.shape[0]):
            c_, R_ = C5.decode_future(S[k], tok["meta"]); cs.append(c_.cpu()); rs.append(R_.cpu())
        comS.append(torch.stack(cs)); RS.append(torch.stack(rs)); taus.append(tok["meta"]["tau"]); ends.append(S[..., -1, :9].float().cpu())
    return torch.cat(comS, 1), torch.cat(RS, 1), np.concatenate(taus, 0), torch.cat(ends, 1)


def energy_score(comS, RS, D, spec):
    """Energy score of the sample distribution of the object end state (position in m / 0.1 + rotation geodesic / 1 rad): E|X - y| - 0.5 E|X - X'|."""
    from opportunistic_play.models import so3
    ct, Rt, _ = X.truth(D, spec); N, B = comS.shape[:2]; ce = comS[:, :, -1]; Re = RS[:, :, -1]
    d_y = ((ce - ct[None, :, -1]).norm(dim=-1) / 0.1) + so3.geodesic(Re, Rt[None, :, -1].expand_as(Re)); term1 = d_y.mean(0)
    if N > 1:
        dd = []
        for i in range(N):
            for j in range(i + 1, N):
                dd.append(((ce[i] - ce[j]).norm(dim=-1) / 0.1) + so3.geodesic(Re[i], Re[j]))
        term2 = torch.stack(dd).mean(0)
    else:
        term2 = torch.zeros(B)
    return (term1 - 0.5 * term2).numpy()


def evaluate(track, setname, tag, kind, path, D, ep, dev, n_samp=8, steps=10):
    f = OUT / f"{track}_{setname}__{tag}.json"
    if f.exists():
        return json.loads(f.read_text())
    t0 = time.time(); spec = D.fixed41(ep); res = dict(track=track, set=setname, tag=tag, kind=kind, model=str(path), n=int(len(ep)), samples=n_samp, steps=steps)
    if kind == "l1":
        wm, remap = G41.load_l1(path, D, dev); comS, RS, lost, tau, _ = G41.predict_l1(wm, D, spec, dev, remap); res["samples"] = int(wm.n_members)
    else:
        model = M5.load(path, dev) if kind == "dit" else (E5.load(path, dev) if kind == "ens" else None); comS, RS, tau, _ = predict(kind, model, D, spec, dev, n_samp, steps)
        if model is not None:
            res["n_params"] = model.n_params(); res["extra"] = {k: model.extra.get(k) for k in ("step",)}
    st, _ = D.state_actions(spec, "cpu"); rows = X.physical(comS, RS, D, spec, tau, st); rows["energy"] = energy_score(comS, RS, D, spec)
    summ = X.summarize(rows, D.e["src"][ep], rows["face_true"]); face = rows["face_true"] > 0.5
    for name, sel in (("all", np.ones(len(ep), bool)), ("face", face), ("noface", ~face)):
        if name in summ:
            summ[name]["energy"] = float(rows["energy"][sel].mean())
    res["summary"] = summ; res["ranking"] = X.ranking(rows, D.e["grp"][ep], D.e["src"][ep]); res["ranking_exp"] = X.ranking(rows, D.e["grp"][ep], D.e["src"][ep], key="mag_p_exp"); res["pred_s"] = time.time() - t0; atomic(res, f); np.savez_compressed(OUT / f"{track}_{setname}__{tag}_rows.npz", **rows, ep=ep); print(f"[gate5] {track} {setname} {tag}: {res['pred_s']:.0f} s", flush=True); return res


def table(track, setname):
    L = [f"| model | n | rot40 all / face / no-face (°) | rot10 / rot20 (°) | pos40 (cm) | closest | spread | energy | face recall | land1 | NLL | mean-rotation rank: ρ / regret (°) / top-1 / top-3 (groups) | per-sample-cost rank: ρ / regret / top-1 | params | s |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|"]
    for f in sorted(OUT.glob(f"{track}_{setname}__*.json")):
        r = json.loads(f.read_text()); s = r["summary"]; a = s["all"]; fc = s.get("face", {}); nf = s.get("noface", {}); rk = r["ranking"].get("all", {}); re_ = r.get("ranking_exp", {}).get("all", {}); fm = lambda x, d=1: "–" if x is None else f"{x:.{d}f}"
        L.append(f"| {r['tag']} | {r['n']} | {fm(a['rot40'])} / {fm(fc.get('rot40'))} / {fm(nf.get('rot40'))} | {fm(a['rot10'])} / {fm(a['rot20'])} | {fm(a['pos40'])} | {fm(a['best'])} | {fm(a['spread'])} | {fm(a.get('energy'), 2)} | {fm(fc.get('face_recall'), 2)} | {fm(fc.get('land1'), 2)} | {fm(a['nll'], 2)} | {fm(rk.get('rho'), 2)} / {fm(rk.get('regret'))} / {fm(rk.get('top1'), 2)} / {fm(rk.get('top3'), 2)} ({rk.get('groups')}) | {fm(re_.get('rho'), 2)} / {fm(re_.get('regret'))} / {fm(re_.get('top1'), 2)} | {r.get('n_params', r.get('samples'))} | {r['pred_s']:.0f} |")
    nm = [json.loads(f.read_text()) for f in OUT.glob(f"{track}_{setname}__nomotion.json")]
    if nm:
        a = nm[0]["summary"]["all"]; L.append(f"\nNo-motion reference: rot40 {a['nm_rot40']:.1f}° (face {nm[0]['summary'].get('face', {}).get('nm_rot40', float('nan')):.1f}°), pos40 {a['nm_pos40']:.1f} cm; n = {a['n']}.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--track", required=True); ap.add_argument("--roots", nargs="+", required=True); ap.add_argument("--set", default="dev"); ap.add_argument("--confirm-roots", nargs="*", default=None, help="for --set confirm: roots whose episodes (all splits) form the confirmation set"); ap.add_argument("--models", nargs="*", default=[], help="kind:path, kind in dit | ens"); ap.add_argument("--baselines", action="store_true"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--steps", type=int, default=10); ap.add_argument("--n", type=int, default=512); ap.add_argument("--groups", type=int, default=64); ap.add_argument("--table", action="store_true"); a = ap.parse_args()
    if a.table:
        t = table(a.track, a.set); (Path("results/phase_5/analysis") / f"table5_{a.track}_{a.set}.md").write_text(t); print(t); return
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); conf_ctx = set(); conf_roots = []
    for r in (a.confirm_roots or []):                                                           # a context dir (has index.json) -> its parent is the root, its name the context
        r = Path(r); conf_roots.append(str(r.parent) if (r / "index.json").exists() else str(r)); conf_ctx.add(r.name if (r / "index.json").exists() else None)
    roots = list(a.roots) + conf_roots; D = C5.Data5(roots); D.feat.to(dev)
    if a.set == "confirm":
        conf = np.array([(str(c) in conf_ctx) or any(x and str(c).startswith(x) for x in conf_ctx) for c in D.e["ctx"]]) if conf_ctx else np.zeros(D.n_ep, bool)
        assert conf.any(), "confirmation set: no episodes matched the confirm roots"; D.e["split"] = np.where(conf, 3, np.where(D.e["split"] == 3, 0, D.e["split"])); ep = heldout(D, a.track, "confirm", a.n, a.groups, splits=(3,))
    else:
        ep = heldout(D, a.track, a.set, a.n, a.groups)
    print(f"[gate5] {a.track} {a.set}: {len(ep)} chunks", flush=True)
    if a.baselines:
        evaluate(a.track, a.set, "nomotion", "nomotion", "", D, ep, dev)
        if Path(G41.BASELINES["l1_38b"]).exists():
            evaluate(a.track, a.set, "l1_38b", "l1", G41.BASELINES["l1_38b"], D, ep, dev)
    for m in a.models:
        kind, path = m.split(":", 1); evaluate(a.track, a.set, f"{kind}5_{Path(path).name}", kind, path, D, ep, dev, a.samples, a.steps)


if __name__ == "__main__":
    main()
