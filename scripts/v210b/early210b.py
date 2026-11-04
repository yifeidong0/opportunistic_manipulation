"""Phase 2.10b early ablations on the 144-trial development panel -> results/oplay210b/early.json and a Markdown table block.
Tick caps: from the 800-tick run of ours210 (success by tick T = outcome under cap T; checked against a 300-tick subset run). Scored proposals K:
ours210_k{48,96,192} at 600 ticks against K = 24 (the 800-tick run read at 600). Counts are over valid trials (controller-free validity file).
  python scripts/v210b/early210b.py"""
import json
from pathlib import Path

import numpy as np

E = Path("results/oplay210b/eval"); D = Path("docs/cross_effector_wm_2_11"); V = json.loads((D / "VALIDITY_210B_dev.json").read_text())["trials"]


def load(ctrl, sub):
    out = {}
    for f in sorted((E / ctrl / sub).glob("*.json")):
        r = json.loads(f.read_text()); out[r["id"]] = dict(id=r["id"], fam=r["family"], st=r["id"].split("_")[1], fix=r["n_fix"] > 0, ok=bool(r["success"]), t=r["t_success"], n=r["n_actions"], wall=r["wall_s"], plan_ms=r["plan_ms"],
                                    dec=r.get("n_decisions") or len(r["log"]["dec"]), reason=r["reason"], valid=V.get(r["id"], {}).get("valid", True))
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def rate(rows, f=lambda r: r["ok"]):
    k = sum(1 for r in rows if f(r)); n = len(rows); return dict(k=k, n=n, pct=round(100 * k / n, 1) if n else None, ci=wilson(k, n))


def groups(rows):
    G = dict(all=rows, ID=[r for r in rows if r["st"] == "id"], OOD=[r for r in rows if r["st"] == "ood"], fixture=[r for r in rows if r["fix"]], no_fixture=[r for r in rows if not r["fix"]])
    for fam in ("reorientation", "reposition", "repose"):
        G[fam] = [r for r in rows if r["fam"] == fam]
    return G


def main():
    out = {}; base = load("ours210", "dev_t800"); rows = [r for r in base.values() if r["valid"]]
    caps = {}
    for T in (300, 400, 600, 800):
        caps[T] = {g: rate(v, lambda r, T=T: r["ok"] and r["t"] <= T) for g, v in groups(rows).items()}
    ts = np.array([r["t"] for r in rows if r["ok"]]); curve = [round(100 * float(np.mean([r["ok"] and r["t"] <= T for r in rows])), 1) for T in range(0, 801, 50)]
    out["caps"] = dict(n=len(rows), by_cap=caps, curve_every_50=curve, auc_0_800=round(float(np.mean(curve)), 1), median_t=float(np.median(ts)) if len(ts) else None, p90_t=float(np.percentile(ts, 90)) if len(ts) else None,
                       timeout_frac_800=round(float(np.mean([(not r["ok"]) and r["n"] >= 800 for r in rows])), 3), safety_stops=sum(1 for r in rows if r["reason"]), mean_wall_s=round(float(np.mean([r["wall"] for r in rows])), 1),
                       mean_ticks_cap={T: round(float(np.mean([min(r["n"], T) for r in rows])), 1) for T in (300, 400, 600, 800)})
    s300 = load("ours210", "dev_t300")
    if s300:
        same = [i for i in s300 if i in base]; out["caps"]["check_300"] = dict(n=len(same), identical=sum(1 for i in same if s300[i]["ok"] == (base[i]["ok"] and base[i]["t"] <= 300) and (not s300[i]["ok"] or s300[i]["t"] == base[i]["t"])))
    K = {}
    k24 = {i: dict(r, ok=r["ok"] and r["t"] <= 600, n=min(r["n"], 600)) for i, r in base.items() if r["valid"]}
    for k, ctrl in ((24, None), (48, "ours210_k48"), (96, "ours210_k96"), (192, "ours210_k192")):
        R_ = k24 if ctrl is None else {i: r for i, r in load(ctrl, "dev_t600").items() if r["valid"]}
        if not R_:
            continue
        ids = [i for i in R_ if i in k24]; rows_k = [R_[i] for i in ids]; ref = [k24[i] for i in ids]
        d = np.array([float(R_[i]["ok"]) - float(k24[i]["ok"]) for i in ids]); bs = [np.mean(np.random.default_rng(b).choice(d, len(d))) for b in range(2000)] if len(d) else [0]
        K[k] = dict(n=len(ids), sr={g: rate(v) for g, v in groups(rows_k).items()}, sr_k24_same_trials=rate(ref), paired_pts=round(100 * float(d.mean()), 1) if len(d) else None, paired_ci=(round(100 * float(np.percentile(bs, 2.5)), 1), round(100 * float(np.percentile(bs, 97.5)), 1)),
                    only_k=int((d > 0).sum()), only_k24=int((d < 0).sum()), plan_ms=round(float(np.mean([r["plan_ms"] for r in rows_k])), 0), wall_s=round(float(np.mean([r["wall"] for r in rows_k])), 1),
                    ticks=round(float(np.mean([r["n"] for r in rows_k])), 1), succ_per_wall_hour=round(3600 * sum(r["ok"] for r in rows_k) / max(sum(r["wall"] for r in rows_k), 1), 2))
    out["K"] = K; Path("results/oplay210b/early.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out)[:3000])


if __name__ == "__main__":
    main()
