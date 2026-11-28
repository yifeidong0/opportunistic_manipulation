"""Phase 4.1 offline gates (PLAN_41 §7-8): identical held-out chunk sets for every model, fixed 40-tick window from the pre-contact tick.
Sets (seeded, frozen on first use -> results/phase_4_1/manifests/set41_<name>.json):
  screen  256 random held-out (val-lineage) chunks + 64 held-out support-change chunks + all members of <= 60 held-out same-start sibling
          groups (>= 3 branches, measured rotation magnitudes not all equal)       -- Gate B screening (promotion only)
  promo   1024 + 256 + <= 250 groups                                              -- promoted variants
  test    test scenes (split 3), seg38 held-out contexts (split 2) and the matched-sibling play's held-out lineages (source 2):
          1500 + 400 + <= 300 groups                                              -- Gate C, after freezing
Models: Phase 4.1 DiT variants (A0 evaluated on the 3.12 natural chunk capped at 40 ticks; A1+ on the fixed window), predicted-mode
conditioning (deployable) plus oracle-mode and no-mode diagnostics for mode-first variants; baselines: no motion, the historical ensemble
(results/phase_3_8/models/l1_38b, the anchor's L1, rolled per tick with the recorded actions) and the 3.11-fine-tuned ensemble (l1_G2_s0).
Metrics (phase41/metrics41): rotation / position error at ticks 10 / 20 / 40, support-change split, closest sample, spread, landing face,
Brier, NLL, invalid rate, factorized-mode macro-F1 and transition timing, same-start ranking (Spearman rho, top-1 regret, top-1 / top-3).
Promotion (pre-registered, PLAN_41 Gate B, vs A0 on the screening set): promising = at least two of {support-change rot40 >= 10 % lower,
mode F1 >= +0.05 (undefined for A0 / A1 = not improved), ranking regret >= 10 % lower or rho >= +0.05} without a > 10 % regression in the
third; ranked by (relative face-error gain + relative regret gain), F1 as tie-breaker; the top PROMOTE_N go to the promotion run.
  PYTHONPATH=src OMP_NUM_THREADS=4 python scripts/v41/gate41.py --watch            # screening of every finished variant, then promote41.txt
  PYTHONPATH=src OMP_NUM_THREADS=4 python scripts/v41/gate41.py --set test --models A7_p A9_p --baselines"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from opportunistic_play.phase41 import chunks41 as C, dit41 as M, metrics41 as X

ROOTS41 = ["results/phase_4_1/data/adm_phase_3_8", "results/phase_4_1/data/adm_phase_3_11"]; ROOT_M = "results/phase_4_1/play/M"; MODELS = Path("results/phase_4_1/models"); OUT = Path("results/phase_4_1/analysis/gate"); MAN = Path("results/phase_4_1/manifests")
BASELINES = dict(l1_38b="results/phase_3_8/models/l1_38b", l1_G2_s0="results/phase_3_11/models/l1_G2_s0"); SCREEN_VARIANTS = ["A0", "A1", "A3", "A4", "A7", "A10"]; PROMOTE_N = 3   # reduced screen (RUN_LOG 04:12); the chain promotes the first PROMOTE_N of its env (1)
CONDS_EXTRA = ("oracle", "none")                                                                 # diagnostic conditionings for mode-first models (--conds pred restricts to the deployable one)
SETCFG = dict(screen=dict(n=256, nface=64, groups=60, splits=(1,), srcs=(0, 1)), promo=dict(n=1024, nface=256, groups=250, splits=(1,), srcs=(0, 1)), test=dict(n=1500, nface=400, groups=300, splits=(2, 3), srcs=(0, 1, 2)))


def atomic(obj, f):
    f = Path(f); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_suffix(".tmp"); t.write_text(json.dumps(obj, indent=1)); os.replace(t, f)


PAUSE = Path("results/phase_4_1/models/.pause")


def thermal_wait():
    """GPU evaluations honour the thermal supervisor's pause file (scripts/v41/thermal41.sh) like the trainer: sleep while it exists."""
    while PAUSE.exists() and os.environ.get("OPLAY_DEVICE", "cpu").startswith("cuda"):
        time.sleep(5)


def heldout(D, name, seed=0):
    """Episode indices of a set (frozen in MAN/set41_<name>.json by (ctx, scene, traj) keys on first use)."""
    cfg = SETCFG[name]; f = MAN / f"set41_{name}.json"; e = D.e
    if f.exists():
        keys = {(k[0], k[1], k[2]) for k in json.loads(f.read_text())["episodes"]}; idx = np.array([i for i in range(D.n_ep) if (str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) in keys]); assert len(idx) == len(keys), f"set {name}: {len(idx)} of {len(keys)} episodes present"; return idx
    rng = np.random.default_rng(seed); sel = []
    ho = np.isin(e["split"], cfg["splits"]) & np.isin(e["src"], cfg["srcs"])
    if name == "test":
        ho = ho | ((e["src"] == 2) & (e["split"] > 0))
    for src in cfg["srcs"]:
        pool = np.where(ho & (e["src"] == src))[0]
        if len(pool) == 0:
            continue
        share = cfg["n"] // len(cfg["srcs"]); sel.append(rng.choice(pool, min(share, len(pool)), replace=False)); fp = np.where(ho & (e["src"] == src) & e["face"])[0]; sel.append(rng.choice(fp, min(cfg["nface"] // len(cfg["srcs"]), len(fp)), replace=False))
    idx = np.where(ho)[0]; order = np.argsort(e["grp"][idx], kind="stable"); gs = e["grp"][idx][order]; cuts = np.flatnonzero(np.diff(gs)) + 1; members = np.split(idx[order], cuts)
    cand = [m for m in members if len(m) >= 3 and np.ptp(e["theta"][m]) > 1.0]; rng.shuffle(cand)
    for m in cand[:cfg["groups"]]:
        sel.append(m)
    idx = np.unique(np.concatenate(sel)); atomic(dict(name=name, cfg=cfg, seed=seed, n=int(len(idx)), episodes=[(str(e["ctx"][i]), int(e["scene"][i]), int(e["traj"][i])) for i in idx]), f); return idx


@torch.no_grad()
def predict_dit(model, D, spec, dev, n_samp, steps, cond="pred", batch=128):
    v = model.cfg; comS = []; RS = []; lost = []; mode_rows = {k: [] for k in ("rel_p", "rel_t", "kin_p", "kin_t", "evt_p", "evt_t", "valid")}; B = len(spec["ep"]); taus = []
    for i in range(0, B, batch):
        thermal_wait()
        sp = {k: np.asarray(v_)[i:i + batch] for k, v_ in spec.items()}; tok = D.build41(sp, dev, n_anch=v["n_anch"], local=v["local"]); tok = M.prepare41(tok, model, dev); b = len(sp["ep"])
        flags = M.make_flags41(model, b, tok["hist_ok"], dev); fq = M.make_flags41(model, b, tok["hist_ok"], dev, query=True); gen = torch.Generator(device=dev); gen.manual_seed(7 + i)
        P = M.predict(model, tok, flags, fq, n=n_samp, steps=steps, gen=gen, cond=cond, mode_gt=tok["mode"]); meta = tok["meta"]; cs = []; rs = []
        for k in range(n_samp):
            c_, R_ = C.decode_future(P["fut"][k], meta); cs.append(c_.cpu()); rs.append(R_.cpu())
        comS.append(torch.stack(cs)); RS.append(torch.stack(rs)); lost.append(((P["fut"][..., C.FUT["lost"][0]] > 0).float().mean(0)).max(-1).values.cpu()); taus.append(meta["tau"])
        if P["logits"] is not None and tok.get("mode") is not None:
            mr = X.mode_rows(P["logits"], tok["mode"], tok["trans"], tok["ended_tok"])
            for k in mode_rows:
                mode_rows[k].append(mr[k])
    return torch.cat(comS, 1), torch.cat(RS, 1), torch.cat(lost), np.concatenate(taus, 0), (mode_rows if mode_rows["valid"] else None)


@torch.no_grad()
def predict_l1(wm, D, spec, dev, remap, batch=256):
    """Ensemble rollout per tick with the recorded actions; member states at ticks 2, 4, ..., 40 (M, B, 20, ...)."""
    comS = []; RS = []; taus = []; B = len(spec["ep"]); oid_save = D.e["oid"].copy(); tid_save = D.e["tid"].copy(); D.e["oid"] = remap[0][D.e["oid"]]; D.e["tid"] = remap[1][D.e["tid"]]
    try:
        for i in range(0, B, batch):
            sp = {k: np.asarray(v_)[i:i + batch] for k, v_ in spec.items()}; st, A = D.state_actions(sp, dev); b = st["com"].shape[0]; Mm = wm.n_members; H = C.H41; tau = np.tile(np.arange(2, H + 1, 2), (b, 1))
            s = {k: v[None].expand(Mm, *v.shape).reshape(Mm * b, *v.shape[1:]).clone() for k, v in st.items()}; wm.net.eval(); wm.freeze_rel = True; com = torch.zeros(Mm, b, C.N41, 3); Rr = torch.zeros(Mm, b, C.N41, 3, 3)
            for h in range(H):
                s, y = wm.step_members(s, A[:, h].repeat(Mm, 1), hard=True)
                if (h + 1) % 2 == 0:
                    com[:, :, (h + 1) // 2 - 1] = s["com"].reshape(Mm, b, 3).cpu(); Rr[:, :, (h + 1) // 2 - 1] = s["cR"].reshape(Mm, b, 3, 3).cpu()
            comS.append(com); RS.append(Rr); taus.append(tau)
    finally:
        D.e["oid"] = oid_save; D.e["tid"] = tid_save
    return torch.cat(comS, 1), torch.cat(RS, 1), torch.zeros(B), np.concatenate(taus, 0), None


def load_l1(path, D, dev):
    from opportunistic_play.models.wm28 import load_any
    wm = load_any(path); wm.to(dev)
    for key, obj in D.objs.items():
        wm.add_object(key, obj)
    for eid in D.feat.tool_ids:
        wm.add_tool(eid)
    wm._stack(); return wm, (np.array([wm.obj_ids[k] for k in D.feat.obj_ids]), np.array([wm.tool_ids[k] for k in D.feat.tool_ids]))


def evaluate(tag, kind, path, D, ep, setname, dev, n_samp=8, steps=10, conds=("pred",)):
    f = OUT / f"{setname}__{tag}.json"
    if f.exists():
        return json.loads(f.read_text())
    t0 = time.time(); res = dict(tag=tag, kind=kind, model=str(path), set=setname, n=int(len(ep)), samples=n_samp, steps=steps, conds={})
    if kind == "dit":
        model = M.load(path, dev); v = model.cfg; spec = D.fixed_nat(ep) if v["n_anch"] == 8 else D.fixed41(ep); res["cfg"] = v; res["extra"] = {k: model.extra.get(k) for k in ("variant", "step")}
        cl = list(conds) + (["oracle", "none"] if (v["mode"] == "first" and "oracle" in CONDS_EXTRA) else [])
        for cond in cl:
            comS, RS, lost, tau, mr = predict_dit(model, D, spec, dev, n_samp, steps, cond=cond); st, _ = D.state_actions(spec, "cpu"); rows = X.physical(comS, RS, D, spec, tau, st, lost)
            r = dict(summary=X.summarize(rows, D.e["src"][ep], rows["face_true"]), ranking=X.ranking(rows, D.e["grp"][ep], D.e["src"][ep]))
            if mr is not None and cond == cl[0]:
                r["mode"] = X.mode_summary(mr)
            res["conds"][cond] = r
            if cond == "pred":
                np.savez_compressed(OUT / f"{setname}__{tag}_rows.npz", **rows, ep=ep)
    elif kind == "l1":
        wm, remap = load_l1(path, D, dev); spec = D.fixed41(ep); comS, RS, lost, tau, _ = predict_l1(wm, D, spec, dev, remap); st, _ = D.state_actions(spec, "cpu"); rows = X.physical(comS, RS, D, spec, tau, st, lost)
        res["conds"]["members"] = dict(summary=X.summarize(rows, D.e["src"][ep], rows["face_true"]), ranking=X.ranking(rows, D.e["grp"][ep], D.e["src"][ep])); res["samples"] = int(wm.n_members); np.savez_compressed(OUT / f"{setname}__{tag}_rows.npz", **rows, ep=ep)
    elif kind == "dit312":                                                                     # Phase 3.12 DiT (40 k steps, chunks312 layout) on the same episodes, natural chunk capped at 40 ticks
        from opportunistic_play.phase312 import dit312 as M312
        model = M312.load(path, dev); spec = D.fixed_nat(ep); comS = []; RS = []; lost = []; taus = []; B = len(ep)
        for i in range(0, B, 128):
            sp = {k: np.asarray(v_)[i:i + 128] for k, v_ in spec.items()}; tok = D.build(sp, dev); b = len(sp["ep"]); flags = M312.make_flags(b, "future", tok["hist_ok"], dev); tp = M312.prepare(tok, "future", None, dev); gen = torch.Generator(device=dev); gen.manual_seed(7 + i)
            S = M312.sample(model, tp, flags, "future", n=n_samp, steps=steps, gen=gen)["fut"]; cs = []; rs = []
            for k in range(n_samp):
                c_, R_ = C.decode_future(S[k], tok["meta"]); cs.append(c_.cpu()); rs.append(R_.cpu())
            comS.append(torch.stack(cs)); RS.append(torch.stack(rs)); lost.append(((S[..., C.FUT["lost"][0]] > 0).float().mean(0)).max(-1).values.cpu()); taus.append(tok["meta"]["tau"])
        comS = torch.cat(comS, 1); RS = torch.cat(RS, 1); lost = torch.cat(lost); tau = np.concatenate(taus, 0); st, _ = D.state_actions(spec, "cpu"); rows = X.physical(comS, RS, D, spec, tau, st, lost)
        res["conds"]["pred"] = dict(summary=X.summarize(rows, D.e["src"][ep], rows["face_true"]), ranking=X.ranking(rows, D.e["grp"][ep], D.e["src"][ep])); np.savez_compressed(OUT / f"{setname}__{tag}_rows.npz", **rows, ep=ep)
    elif kind == "nomotion":
        spec = D.fixed41(ep); st, _ = D.state_actions(spec, "cpu"); B = len(ep); tau = np.tile(np.arange(2, C.H41 + 1, 2), (B, 1)); comS = st["com"][None, :, None].expand(1, B, C.N41, 3); RS = st["cR"][None, :, None].expand(1, B, C.N41, 3, 3)
        rows = X.physical(comS, RS, D, spec, tau, st); res["conds"]["none"] = dict(summary=X.summarize(rows, D.e["src"][ep], rows["face_true"]), ranking=X.ranking(rows, D.e["grp"][ep], D.e["src"][ep]))
    res["pred_s"] = time.time() - t0; atomic(res, f); print(f"[gate41] {setname} {tag}: {res['pred_s']:.0f} s", flush=True); return res


def headline(r, cond=None):
    cond = cond or (list(r["conds"])[0]); c = r["conds"][cond]; s = c["summary"]; rk = c.get("ranking", {}).get("all", {}); m = c.get("mode", {})
    return dict(cond=cond, rot40_face=s.get("face", {}).get("rot40"), rot40_noface=s.get("noface", {}).get("rot40"), rot40=s["all"]["rot40"], pos40=s["all"]["pos40"], best=s["all"]["best"], spread=s["all"]["spread"], nll=s["all"]["nll"], invalid=s["all"]["invalid"], face_recall=s.get("face", {}).get("face_recall"), land1=s.get("face", {}).get("land1"),
                mode_f1=m.get("mode_f1"), kin_f1=m.get("kin_f1"), evt_f1=m.get("evt_f1"), rel_f1=m.get("rel_macro_f1"), rho=rk.get("rho"), regret=rk.get("regret"), top1=rk.get("top1"), top3=rk.get("top3"), groups=rk.get("groups"))


def promote(results):
    """Pre-registered Gate B screening verdict vs A0 (see module docstring). results: tag -> evaluation json (screen set)."""
    if "A0" not in results:
        return None
    a0 = headline(results["A0"]); rows = {}
    for tag, r in results.items():
        h = headline(r); d_face = (a0["rot40_face"] - h["rot40_face"]) / a0["rot40_face"]; d_reg = (a0["regret"] - h["regret"]) / a0["regret"] if a0["regret"] else 0.0; d_rho = (h["rho"] or 0) - (a0["rho"] or 0); d_f1 = (h["mode_f1"] or 0.0)
        c_face = d_face >= 0.10; c_f1 = d_f1 >= 0.05; c_rank = (d_reg >= 0.10) or (d_rho >= 0.05); reg_face = d_face < -0.10; reg_rank = (d_reg < -0.10) and (d_rho < -0.05); reg_f1 = False
        n_ok = int(c_face) + int(c_f1) + int(c_rank); regress = (reg_face and not c_face) or (reg_rank and not c_rank); promising = n_ok >= 2 and not regress
        rows[tag] = dict(headline=h, d_face=d_face, d_regret=d_reg, d_rho=d_rho, mode_f1=d_f1, criteria=dict(face=c_face, f1=c_f1, rank=c_rank), regression=regress, promising=promising, score=d_face + d_reg, tiebreak=d_f1)
    order = sorted(rows, key=lambda t: (-int(rows[t]["promising"]), -rows[t]["score"], -rows[t]["tiebreak"])); top = [t for t in order if t != "A0"][:PROMOTE_N]
    return dict(rule=__doc__.split("Promotion (pre-registered")[1].split("\n  PYTHONPATH")[0].strip(), A0=a0, rows=rows, order=order, promoted=top, n_promoted=PROMOTE_N)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--watch", action="store_true"); ap.add_argument("--set", default="screen", choices=sorted(SETCFG)); ap.add_argument("--models", nargs="*", default=None); ap.add_argument("--baselines", action="store_true"); ap.add_argument("--with-M", action="store_true"); ap.add_argument("--samples", type=int, default=8); ap.add_argument("--steps", type=int, default=10); ap.add_argument("--stop-file", default="results/phase_4_1/analysis/.gate_stop"); ap.add_argument("--conds", default="all", choices=["all", "pred"]); a = ap.parse_args()
    global CONDS_EXTRA
    if a.conds == "pred":
        CONDS_EXTRA = ()
    dev = os.environ.get("OPLAY_DEVICE", "cpu"); roots = ROOTS41 + ([ROOT_M] if (a.with_M or a.set == "test") else []); t_ = time.time(); D = C.Data41(roots); D.feat.to(dev); print(f"[gate41] data {D.n_ep} episodes, load {time.time() - t_:.0f} s", flush=True)
    if a.watch:
        ep = heldout(D, "screen"); print(f"[gate41] screening set {len(ep)} chunks", flush=True); evaluate("nomotion", "nomotion", "", D, ep, "screen", dev)
        for tag, p in BASELINES.items():
            if Path(p).exists():
                evaluate(tag, "l1", p, D, ep, "screen", dev)
        done = {}; ep_p = None
        while not Path(a.stop_file).exists():
            for v in SCREEN_VARIANTS:
                if v not in done and (MODELS / v / "metrics.json").exists():
                    done[v] = evaluate(v, "dit", MODELS / v, D, ep, "screen", dev, a.samples, a.steps); atomic(dict(n=len(done), tags=sorted(done)), OUT / "screen_progress.json")
            if all(v in done for v in SCREEN_VARIANTS) and not (OUT.parent / "promote41.txt").exists():
                P = promote(done); atomic(P, OUT.parent / "screen41.json"); (OUT.parent / "promote41.txt").write_text("# Phase 4.1 promoted variants (scripts/v41/gate41.py promote(), screening set)\n" + "\n".join(P["promoted"]) + "\n"); print(f"[gate41] promoted {P['promoted']}", flush=True)
            if (OUT.parent / "promote41.txt").exists():
                prom = [l.strip() for l in (OUT.parent / "promote41.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
                if ep_p is None:
                    ep_p = heldout(D, "promo"); evaluate("nomotion", "nomotion", "", D, ep_p, "promo", dev)
                    for tag, p in BASELINES.items():
                        if Path(p).exists():
                            evaluate(tag, "l1", p, D, ep_p, "promo", dev)
                    for v in prom:
                        evaluate(v, "dit", MODELS / v, D, ep_p, "promo", dev, a.samples, a.steps)
                for v in prom:
                    if (MODELS / f"{v}_p" / "metrics.json").exists() and not (OUT / f"promo__{v}_p.json").exists():
                        evaluate(f"{v}_p", "dit", MODELS / f"{v}_p", D, ep_p, "promo", dev, a.samples, a.steps)
                if all((OUT / f"promo__{v}_p.json").exists() for v in prom):
                    print("[gate41] promotion evaluations done", flush=True); break
            time.sleep(60)
        return
    ep = heldout(D, a.set); print(f"[gate41] set {a.set}: {len(ep)} chunks", flush=True)
    if a.baselines:
        evaluate("nomotion", "nomotion", "", D, ep, a.set, dev)
        for tag, p in BASELINES.items():
            if Path(p).exists():
                evaluate(tag, "l1", p, D, ep, a.set, dev)
    for v in (a.models or []):                                                                  # "tag" (under results/phase_4_1/models), "tag=path" (Phase 4.2 cells) or "dit312:tag=path" (Phase 3.12 DiT reference)
        kind = "dit"
        if v.startswith("dit312:"):
            kind = "dit312"; v = v[7:]
        tag, path = (v.split("=", 1) if "=" in v else (v, MODELS / v)); evaluate(tag, kind, Path(path), D, ep, a.set, dev, a.samples, a.steps)


if __name__ == "__main__":
    main()
