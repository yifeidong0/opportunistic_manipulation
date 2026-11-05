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

E2 = Path("results/phase_2_12/e2"); D = json.load(open("results/phase_2_12/DESIGN_212.json")); D["sessions"] = D["sessions"] + sum((json.load(open(f"results/phase_2_12/DESIGN_212_{e}.json"))["sessions"] for e in ("ext1", "ext2") if __import__("os").path.exists(f"results/phase_2_12/DESIGN_212_{e}.json")), []); BUD = 4000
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
        rows.append(dict(scene=i, tick=cum, mode=m, bin=gbin(r.get("theta") or {}), onset=e["tilt_peak"] >= 25.0, settled=e["tilt_settled"] >= 25.0, hf=hf, src=r.get("source"), atlas=r.get("atlas"), dec=(i, r.get("decision_trace")), k=r.get("k212")))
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
    by_mode = {}                                                             # per target mode of the atlas quota: proposed -> IK-feasible -> selected -> executed -> realised
    trs = [(i, t) for i, t in traces if i < nscenes]
    for md in ("tip", "pivot", "fixture", "slide"):
        P_ = [(i, t, int(k)) for i, t in trs for k, q in enumerate(t["proposed"]) if q["src"] == "atlas" and (q.get("atlas") or {}).get("mode") == md]
        ex = [x for x in at_ex if (x["atlas"] or {}).get("intended") == md]
        by_mode[md] = dict(proposed=len(P_), feasible=sum(1 for i, t, k in P_ if t["walked"].get(str(k))), selected=sum(1 for i, t, k in P_ if k in (t["selected"] or [])), executed=len(ex), realised=sum(1 for x in ex if x["mode"] == md))
    halves = {md: [sum(1 for x in at_ex if (x["atlas"] or {}).get("intended") == md and x["tick"] < BUD / 2 and x["mode"] == md), sum(1 for x in at_ex if (x["atlas"] or {}).get("intended") == md and x["tick"] < BUD / 2),
                   sum(1 for x in at_ex if (x["atlas"] or {}).get("intended") == md and x["tick"] >= BUD / 2 and x["mode"] == md), sum(1 for x in at_ex if (x["atlas"] or {}).get("intended") == md and x["tick"] >= BUD / 2)] for md in ("tip", "pivot", "fixture", "slide")}
    src_all = Counter(x["src"] for x in rows); src_tip = Counter(x["src"] for x in rows if x["mode"] == "tip"); src_set = Counter(x["src"] for x in rows if x["settled"])
    sc0 = [x for x in rows if x["scene"] == 0]; sc0_full = nscenes > 1
    dec = {}                                                                 # decision level: a decision state offers a tip if any of its labelled branches tipped
    for x, r in zip(rows, [r for i, r, hf in recs][:len(rows)]):
        dec.setdefault((x["scene"], r.get("decision_trace")), dict(decision=r.get("decision"), br=[]))["br"].append((x["src"] + (":" + x["atlas"]["intended"] if x["src"] == "atlas" and x["atlas"] else ""), x["mode"]))
    fam = {}
    for k, v in dec.items():
        av = any(m == "tip" for _, m in v["br"])
        for src, m in v["br"]:
            c = fam.setdefault(src, [0, 0, 0]); c[0] += av and m == "tip"; c[1] += av; c[2] += not av
    d0 = {str(k[0]): [sum(m == "tip" for _, m in v["br"]), len(v["br"])] for k, v in dec.items() if v["decision"] == 0}
    return dict(ticks=cum, n=len(rows), modes=dict(Counter(x["mode"] for x in rows)), onset=sum(x["onset"] for x in rows), settled=sum(x["settled"] for x in rows), unique=len(seen), unique_per_1k=round(1000 * len(seen) / max(cum, 1), 2),
                curve=curve, first_face_change=first, no_contact=round(sum(x["mode"] == "no contact" for x in rows) / max(len(rows), 1), 3), repeat=round(rep, 3), top_bin=round(float(p.max()) if len(p) else 0, 3),
                entropy=round(float(-(p * np.log(p + 1e-12)).sum()), 3) if len(p) else 0.0, hf_per_1k=round(1000 * sum(x["hf"] for x in rows) / max(cum, 1), 1),
                funnel=dict(proposed=prop, walked=walked, feasible=feas, selected=sel, executed=len(rows)), atlas=dict(proposed=at_prop, walked=at_walk, feasible=at_feas, selected=at_sel, executed=len(at_ex), realised_intended=at_real), atlas_by_mode=by_mode, atlas_halves=halves,
                source_branches=dict(src_all), source_tip=dict(src_tip), source_settled=dict(src_set), decisions=len(dec), decisions_with_tip=sum(any(m == "tip" for _, m in v["br"]) for v in dec.values()), family_tip=fam, decision0=d0, scene0=dict(complete=sc0_full, ticks=(sc0[-1]["tick"] if sc0 else 0), tip=sum(x["mode"] == "tip" for x in sc0), settled=sum(x["settled"] for x in sc0), branches=len(sc0)))


def main():
    S = {}
    for x in D["sessions"]:
        tag = x.get("tag", x["arm"]); d = E2 / tag / x["tool"].split(":")[1] / x["scene"] / f"s{x['seed']}" / "ds"; f = d / "index.json"
        if f.exists() and json.loads(f.read_text())["ticks"] >= x["budget"]:
            S[(tag, x["tool"], x["scene"], x["seed"])] = session(d)
    arms = {}
    for arm in ("A", "D", "E", "F", "Ez", "Fz"):
        V = [v for k, v in S.items() if k[0] == arm]
        if not V:
            continue
        agg = lambda key: round(float(np.mean([v[key] for v in V])), 3); modes = Counter()
        for v in V:
            modes.update(v["modes"])
        n = sum(modes.values())
        arms[arm] = dict(sessions=len(V), unique_per_1k=agg("unique_per_1k"), no_contact=agg("no_contact"), repeat=agg("repeat"), top_bin=agg("top_bin"), entropy=agg("entropy"), hf_per_1k=agg("hf_per_1k"),
                         onset=sum(v["onset"] for v in V), settled=sum(v["settled"] for v in V), branches=n, mode_share={m: round(c / n, 3) for m, c in modes.items()},
                         first_face_change=[v["first_face_change"] for v in V], funnel={k: sum(v["funnel"][k] for v in V) for k in V[0]["funnel"]}, atlas={k: sum(v["atlas"][k] for v in V) for k in V[0]["atlas"]},
                         atlas_by_mode={md: {k: sum(v["atlas_by_mode"][md][k] for v in V) for k in V[0]["atlas_by_mode"][md]} for md in V[0]["atlas_by_mode"]},
                         source_branches=dict(sum((Counter(v["source_branches"]) for v in V), Counter())), source_tip=dict(sum((Counter(v["source_tip"]) for v in V), Counter())), source_settled=dict(sum((Counter(v["source_settled"]) for v in V), Counter())),
                         onset_per_session=round(sum(v["onset"] for v in V) / len(V), 2), settled_per_session=round(sum(v["settled"] for v in V) / len(V), 2),
                         atlas_halves={md: [sum(v["atlas_halves"][md][i] for v in V) for i in range(4)] for md in V[0]["atlas_halves"]},
                         decisions=sum(v["decisions"] for v in V), decisions_with_tip=sum(v["decisions_with_tip"] for v in V),
                         family_tip={f: [sum(v["family_tip"].get(f, [0, 0, 0])[i] for v in V) for i in range(3)] for f in sorted({f for v in V for f in v["family_tip"]})})
    pairs = {}
    for arm in ("D", "E", "F"):
        d = [S[(arm,) + k[1:]]["unique_per_1k"] - S[k]["unique_per_1k"] for k in S if k[0] == "A" and (arm,) + k[1:] in S]
        ds = [S[(arm,) + k[1:]]["settled"] - S[k]["settled"] for k in S if k[0] == "A" and (arm,) + k[1:] in S]
        dt = [S[(arm,) + k[1:]]["modes"].get("tip", 0) - S[k]["modes"].get("tip", 0) for k in S if k[0] == "A" and (arm,) + k[1:] in S]
        bs = (lambda v: None if len(v) < 2 else [round(float(np.mean(v)), 2)] + [round(float(x), 2) for x in np.percentile([np.mean(np.random.default_rng(b).choice(v, len(v))) for b in range(2000)], [2.5, 97.5])] + [len(v)])
        pairs[f"{arm}-A"] = dict(n=len(d), unique_per_1k=bs(d), settled=bs(ds), tip=bs(dt), wins_settled=[sum(x > 0 for x in ds), sum(x == 0 for x in ds), sum(x < 0 for x in ds)])
    for a, b in (("Ez", "Fz"), ("E", "F")):                                   # frozen-atlas mechanism test (DESIGN_212_ext2): wall-target realisation, paired sessions
        ks = [k for k in S if k[0] == a and (b,) + k[1:] in S and (k[3] in (1, 2))]
        def wall(arm, k):
            x = S[(arm,) + k[1:]]["atlas_by_mode"]["fixture"]; return x["realised"], x["executed"]
        ra = [wall(a, k) for k in ks]; rb = [wall(b, k) for k in ks]
        if ks:
            rng = np.random.default_rng(0); bt = []
            for _ in range(2000):
                ii = rng.integers(len(ks), size=len(ks)); na = sum(ra[i][1] for i in ii); nb = sum(rb[i][1] for i in ii)
                if na and nb:
                    bt.append(sum(ra[i][0] for i in ii) / na - sum(rb[i][0] for i in ii) / nb)
            pairs[f"{a}-{b} wall targets"] = dict(n=len(ks), a=[sum(x[0] for x in ra), sum(x[1] for x in ra)], b=[sum(x[0] for x in rb), sum(x[1] for x in rb)], diff=[round(float(np.mean(bt)), 3)] + [round(float(v), 3) for v in np.percentile(bt, [2.5, 97.5])] if bt else None)
    d0 = {}                                                                 # identical start states (arm-independent scene seeds): decision 0 of each scene reached by all four arms
    for k, v in S.items():
        for i, x in v["decision0"].items():
            if k[0] in "ADEF":
                d0.setdefault("|".join(map(str, k[1:])) + f"|scene{i}", {})[k[0]] = x
    d0 = {k: v for k, v in d0.items() if len(v) == 4}
    out = dict(budget=BUD, n_sessions=len(S), arms=arms, paired=pairs, decision0=d0, decision0_total={a: [sum(v[a][0] for v in d0.values()), sum(v[a][0] > 0 for v in d0.values()), len(d0)] for a in "ADEF"} if d0 else {}, sessions={"|".join(map(str, k)): v for k, v in S.items()})
    Path("results/phase_2_12/e2_summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(dict(n=len(S), arms={a: {k: v for k, v in x.items() if k not in ("first_face_change",)} for a, x in arms.items()}, paired=pairs))[:3000])


if __name__ == "__main__":
    main()
