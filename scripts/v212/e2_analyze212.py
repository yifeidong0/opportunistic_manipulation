"""E2 analysis -> results/phase_2_12/e2_summary.json. A session = (arm, B tool, scene, seed); everything is truncated at the same 4,000 charged
simulator ticks (every labelled branch counts, counterfactuals included). Paired contrasts use sessions with identical (tool, scene, seed).
  per session  realised-mode histogram, tip onset and settled face change, unique (mode x contact-geometry) bins and their discovery curve, first settled
               face change (censored), no-contact share, repeat share (same bin as the previous branch), top-bin share, contact-region entropy, ticks
               above 45 N per 1k ticks, proposal funnel (proposed / IK-feasible / selected / executed) and, for atlas arms, what happened to atlas picks
  contact-geometry bin = (face of the object hull hit: dominant signed axis of the body-frame contact point / extents, dominant signed axis of the
                         approach direction); with the mode it gives the discovery key
  python scripts/v212/e2_analyze212.py"""
import glob, json
from collections import Counter
from pathlib import Path

import numpy as np

E2 = Path("results/phase_2_12/e2"); D = json.load(open("results/phase_2_12/DESIGN_212.json")); BUD = 4000
import sys
sys.path.insert(0, "src")
from opportunistic_play.bench210b.atlas210b import mode_of


def gbin(th):
    s = np.asarray(th.get("s", [0, 0, 0]), float); a = np.asarray(th.get("a", [0, 0, 0]), float); i = int(np.argmax(np.abs(s))); j = int(np.argmax(np.abs(a)))
    return f"{'+-'[int(s[i] < 0)]}{'xyz'[i]}/{'+-'[int(a[j] < 0)]}{'xyz'[j]}"


def session(d):
    I = json.loads((d / "index.json").read_text()); recs = []; traces = []
    for i in range(len(I["scenes"])):
        R = json.loads((d / f"rec_{i:05d}.json").read_text()); T = json.loads((d / f"trace_{i:05d}.json").read_text()) if (d / f"trace_{i:05d}.json").exists() else []
        z = np.load(d / f"ticks_{i:05d}.npz") if (d / f"ticks_{i:05d}.npz").exists() else None
        for r in R:
            hf = 0
            if z is not None and r.get("tick_key") is not None and f"{r['tick_key']}/Fr" in z.files:
                Fr = z[f"{r['tick_key']}/Fr"]; hf = int(np.nansum(Fr[:, 0] > 45.0)) if len(Fr) else 0
            recs.append((i, r, hf))
        traces += [(i, t) for t in T]
    cum = 0; rows = []
    for i, r, hf in recs:
        t = r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0)
        if cum + t > BUD:
            break
        cum += t; e = r["effect"]; contact = e["contact"] > 0; m = mode_of(r["graph"], e) if contact else "no contact"
        rows.append(dict(scene=i, tick=cum, mode=m, bin=gbin(r.get("theta") or {}), onset=e["tilt_peak"] >= 25.0, settled=e["tilt_settled"] >= 25.0, hf=hf, src=r.get("source"), atlas=r.get("atlas")))
    keys = [(x["mode"], x["bin"]) for x in rows if x["mode"] != "no contact"]; seen = set(); curve = []
    for x in rows:
        if x["mode"] != "no contact":
            seen.add((x["mode"], x["bin"]))
        curve.append((x["tick"], len(seen)))
    bc = Counter(x["bin"] for x in rows if x["mode"] != "no contact"); p = np.array(list(bc.values()), float); p = p / p.sum() if p.sum() else p
    rep = sum(1 for a, b in zip(rows, rows[1:]) if a["bin"] == b["bin"] and a["mode"] == b["mode"]) / max(len(rows) - 1, 1)
    first = next((x["tick"] for x in rows if x["settled"]), None)
    nscenes = max([x["scene"] for x in rows], default=-1) + 1; tr = [t for i, t in traces if i < nscenes]
    prop = sum(len(t["proposed"]) for t in tr); walked = sum(len(t["walked"]) for t in tr); feas = sum(sum(t["walked"].values()) for t in tr); sel = sum(len(t["selected"] or []) for t in tr)
    at_prop = sum(sum(1 for q in t["proposed"] if q["src"] == "atlas") for t in tr)
    at_walk = sum(sum(1 for k, v in t["walked"].items() if t["proposed"][int(k)]["src"] == "atlas") for t in tr); at_feas = sum(sum(1 for k, v in t["walked"].items() if v and t["proposed"][int(k)]["src"] == "atlas") for t in tr)
    at_sel = sum(sum(1 for k in (t["selected"] or []) if k is not None and t["proposed"][int(k)]["src"] == "atlas") for t in tr)
    at_ex = [x for x in rows if x["src"] == "atlas"]; at_real = sum(1 for x in at_ex if x["atlas"] and x["atlas"].get("intended") == x["mode"])
    return dict(ticks=cum, n=len(rows), modes=dict(Counter(x["mode"] for x in rows)), onset=sum(x["onset"] for x in rows), settled=sum(x["settled"] for x in rows), unique=len(seen), unique_per_1k=round(1000 * len(seen) / max(cum, 1), 2),
                curve=curve, first_face_change=first, no_contact=round(sum(x["mode"] == "no contact" for x in rows) / max(len(rows), 1), 3), repeat=round(rep, 3), top_bin=round(float(p.max()) if len(p) else 0, 3),
                entropy=round(float(-(p * np.log(p + 1e-12)).sum()), 3) if len(p) else 0.0, hf_per_1k=round(1000 * sum(x["hf"] for x in rows) / max(cum, 1), 1),
                funnel=dict(proposed=prop, walked=walked, feasible=feas, selected=sel, executed=len(rows)), atlas=dict(proposed=at_prop, walked=at_walk, feasible=at_feas, selected=at_sel, executed=len(at_ex), realised_intended=at_real))


def main():
    S = {}
    for x in D["sessions"]:
        d = E2 / x["arm"] / x["tool"].split(":")[1] / x["scene"] / f"s{x['seed']}" / "ds"; f = d / "index.json"
        if f.exists() and json.loads(f.read_text())["ticks"] >= x["budget"]:
            S[(x["arm"], x["tool"], x["scene"], x["seed"])] = session(d)
    arms = {}
    for arm in "ADEF":
        V = [v for k, v in S.items() if k[0] == arm]
        if not V:
            continue
        agg = lambda key: round(float(np.mean([v[key] for v in V])), 3); modes = Counter()
        for v in V:
            modes.update(v["modes"])
        n = sum(modes.values())
        arms[arm] = dict(sessions=len(V), unique_per_1k=agg("unique_per_1k"), no_contact=agg("no_contact"), repeat=agg("repeat"), top_bin=agg("top_bin"), entropy=agg("entropy"), hf_per_1k=agg("hf_per_1k"),
                         onset=sum(v["onset"] for v in V), settled=sum(v["settled"] for v in V), branches=n, mode_share={m: round(c / n, 3) for m, c in modes.items()},
                         first_face_change=[v["first_face_change"] for v in V], funnel={k: sum(v["funnel"][k] for v in V) for k in V[0]["funnel"]}, atlas={k: sum(v["atlas"][k] for v in V) for k in V[0]["atlas"]})
    pairs = {}
    for arm in "DEF":
        d = [S[(arm,) + k[1:]]["unique_per_1k"] - S[k]["unique_per_1k"] for k in S if k[0] == "A" and (arm,) + k[1:] in S]
        ds = [S[(arm,) + k[1:]]["settled"] - S[k]["settled"] for k in S if k[0] == "A" and (arm,) + k[1:] in S]
        pairs[f"{arm}-A"] = dict(n=len(d), unique_per_1k=round(float(np.mean(d)), 2) if d else None, settled=round(float(np.mean(ds)), 2) if ds else None)
    out = dict(budget=BUD, n_sessions=len(S), arms=arms, paired=pairs, sessions={"|".join(map(str, k)): v for k, v in S.items()})
    Path("results/phase_2_12/e2_summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(dict(n=len(S), arms={a: {k: v for k, v in x.items() if k not in ("first_face_change",)} for a, x in arms.items()}, paired=pairs))[:3000])


if __name__ == "__main__":
    main()
