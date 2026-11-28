"""Phase 5 5.28 seed aggregation: per track / set / model class, mean ± std over seeds of the gate5 records (s0 from results/phase_5/5.21 at 6k
steps, s1 / s2 from results/phase_5/5.28) for rotation error at tick 40 (all / support change), closest sample, spread, energy score, same-start
ρ and regret (mean-rotation and per-sample aggregators), plus the paired seed-wise difference DiT − ensemble with its range. References (no
motion, historical ensemble) are seed-free. -> results/phase_5/analysis/seeds5_<track>_<set>.md and seeds5.json.
  python3 scripts/v5/seeds5.py"""
import json
from pathlib import Path

import numpy as np

G = Path("results/phase_5/analysis/gate"); OUT = Path("results/phase_5/analysis"); TAGS = dict(dit=["dit5_dit_x0_s0_6k", "dit5_dit_x0_s1", "dit5_dit_x0_s2"], ens=["ens5_ens_s0_6k", "ens5_ens_s1", "ens5_ens_s2"])


def pick(r):
    s = r["summary"]; a = s["all"]; fc = s.get("face", {}); rk = r["ranking"].get("all", {}); re_ = r.get("ranking_exp", {}).get("all", {})
    return dict(rot40=a["rot40"], rot40_face=fc.get("rot40"), rot10=a["rot10"], pos40=a["pos40"], best=a["best"], spread=a["spread"], energy=a.get("energy"), face_recall=fc.get("face_recall"), rho=rk.get("rho"), regret=rk.get("regret"), top1=rk.get("top1"), rho_exp=re_.get("rho"), regret_exp=re_.get("regret"))


def main():
    allres = {}
    for T in ("B", "H"):
        for setname in ("dev", "confirm"):
            rows = {}; L = [f"# 5.28 seeds — track {T}, set {setname} (6,000 steps; s0 from 5.21, s1 / s2 from 5.28; mean ± std over available seeds)", "", "| model | seeds | rot40 all (°) | rot40 support change (°) | rot10 (°) | pos40 (cm) | closest | spread | energy | face recall | ρ / regret (°) [mean rotation] | ρ / regret [per sample] |", "|---|---:|---|---|---|---|---|---|---|---|---|---|"]
            for m, tags in TAGS.items():
                vals = [pick(json.loads((G / f"{T}_{setname}__{t}.json").read_text())) for t in tags if (G / f"{T}_{setname}__{t}.json").exists()]
                if not vals:
                    continue
                agg = {k: (float(np.mean([v[k] for v in vals if v[k] is not None])), float(np.std([v[k] for v in vals if v[k] is not None]))) if any(v[k] is not None for v in vals) else (None, None) for k in vals[0]}; rows[m] = dict(n=len(vals), per_seed=vals, agg=agg)
                f = lambda k, d=1: "–" if agg[k][0] is None else f"{agg[k][0]:.{d}f} ± {agg[k][1]:.{d}f}"
                L.append(f"| {m} | {len(vals)} | {f('rot40')} | {f('rot40_face')} | {f('rot10')} | {f('pos40')} | {f('best')} | {f('spread')} | {f('energy', 2)} | {f('face_recall', 2)} | {f('rho', 2)} / {f('regret')} | {f('rho_exp', 2)} / {f('regret_exp')} |")
            for t, lab in (("l1_38b", "historical ensemble (reference)"), ("nomotion", "no motion (reference)")):
                fp = G / f"{T}_{setname}__{t}.json"
                if fp.exists():
                    v = pick(json.loads(fp.read_text())); g = lambda k, d=1: "–" if v[k] is None else f"{v[k]:.{d}f}"
                    L.append(f"| {lab} | – | {g('rot40')} | {g('rot40_face')} | {g('rot10')} | {g('pos40')} | {g('best')} | {g('spread')} | {g('energy', 2)} | {g('face_recall', 2)} | {g('rho', 2)} / {g('regret')} | {g('rho_exp', 2)} / {g('regret_exp')} |")
            if "dit" in rows and "ens" in rows:
                n = min(rows["dit"]["n"], rows["ens"]["n"]); diffs = {k: [rows["dit"]["per_seed"][i][k] - rows["ens"]["per_seed"][i][k] for i in range(n) if rows["dit"]["per_seed"][i][k] is not None and rows["ens"]["per_seed"][i][k] is not None] for k in ("rot40", "rot40_face", "regret", "regret_exp", "energy")}
                L.append("\nPaired seed-wise DiT − ensemble (negative = DiT better): " + "; ".join(f"{k}: mean {np.mean(v):+.2f}, range [{min(v):+.2f}, {max(v):+.2f}] over {len(v)} seeds" for k, v in diffs.items() if v))
                rows["paired"] = {k: dict(mean=float(np.mean(v)), min=float(min(v)), max=float(max(v)), n=len(v)) for k, v in diffs.items() if v}
            allres[f"{T}_{setname}"] = rows; (OUT / f"seeds5_{T}_{setname}.md").write_text("\n".join(L) + "\n"); print("\n".join(L[3:]) if len(L) > 3 else f"{T} {setname}: nothing"); print()
    (OUT / "seeds5.json").write_text(json.dumps(allres, indent=1))


if __name__ == "__main__":
    main()
