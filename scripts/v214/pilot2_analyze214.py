"""Pilot-2 keep rules (DECISIONS 12): per arm, paired differences vs the G0c development sessions (seeds 11-12, 6 contexts): distinct nodes,
node AUC @20 % (mean of the discovery curve over the first 20 % of the budget), final transitions, tool-induced face changes; plus the transfer funnel
for Gt2 / Gt2s / Gt. Keep: Gv (Gf) if mean dNodes > 0 and > its shuffled control's; Gt2 if dAUC20 > 0 and > Gt2s and > Gt.
-> results/phase_2_14/pilot2/summary_pilot2.json   python scripts/v214/pilot2_analyze214.py"""
import json
from pathlib import Path

import numpy as np

CT = ["T0-O0-i", "T0-O1-ii", "T0-O2-iii", "T1-O1-iii", "T1-O2-i", "T1-O3-ii"]; B = 12000


def sess(d):
    f = d / "index.json"
    if not f.exists() or json.loads(f.read_text()).get("status") != "COMPLETE":
        return None
    I = json.loads(f.read_text()); E = sorted([e for e in json.loads((d / "graph.json").read_text())["edges"] if e["charged_after"] <= B], key=lambda e: e["charged_after"]); nodes = set(); tr = set(); c = []
    for e in E:
        nodes.add(e["src"]["key"]); nodes.add(e["dst"]["key"]); tr.add((e["src"]["cell"], e["mode"], e["dst"]["cell"])); c.append((e["charged_after"], len(nodes)))
    at = lambda g: next((v for t, v in reversed(c) if t <= g * B), 0); auc20 = float(np.mean([at(g) for g in np.linspace(0.02, 0.2, 10)]))
    T = []
    for i in range(len(I["scenes"])):
        p = d / f"trace_{i:05d}.json"
        if p.exists():
            T += json.loads(p.read_text())
    mp = [m for t in T for m in t.get("mapped", [])]; gm = [e for e in E if e["family"] == "gmap"]
    return dict(nodes=len(nodes), trans=len(tr), auc20=auc20, tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in E), funnel=dict(retrieved=len(mp), ik=sum(bool(m.get("ik")) for m in mp), selected=sum(bool(m.get("selected")) for m in mp), executed=sum(bool(m["executed"]) for m in mp), new_node=sum(e["dst"]["key"] != e["src"]["key"] for e in gm), face_change=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in gm)))


def boot(v, n=4000):
    v = np.asarray(v, float); rng = np.random.default_rng(0); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def main():
    base = {(s, c): sess(Path(f"results/phase_2_14/dev/G0c/s{s}/{c}")) for s in (11, 12) for c in CT}; out = {}
    for arm in ("Gv", "Gvs", "Gf", "Gfs", "Gt2", "Gt2s", "Gt"):
        d = []; fun = {}
        for (s, c), b in base.items():
            g = sess(Path(f"results/phase_2_14/pilot2/{arm}/s{s}/{c}"))
            if g and b:
                d.append({k: g[k] - b[k] for k in ("nodes", "trans", "auc20", "tips")})
                for k, v in g["funnel"].items():
                    fun[k] = fun.get(k, 0) + v
        if d:
            out[arm] = dict(n=len(d), **{k: boot([x[k] for x in d]) for k in ("nodes", "trans", "auc20", "tips")}, funnel=fun)
    keep = {}
    for a, s_ in (("Gv", "Gvs"), ("Gf", "Gfs")):
        if a in out and s_ in out:
            keep[a] = bool(out[a]["nodes"][0] > 0 and out[a]["nodes"][0] > out[s_]["nodes"][0])
    if "Gt2" in out:
        keep["Gt2"] = bool(out["Gt2"]["auc20"][0] > 0 and all(out["Gt2"]["auc20"][0] > out[x]["auc20"][0] for x in ("Gt2s", "Gt") if x in out))
    Path("results/phase_2_14/pilot2/summary_pilot2.json").write_text(json.dumps(dict(settings=out, keep=keep), indent=1))
    for a, v in out.items():
        print(a, "n", v["n"], "nodes", v["nodes"], "auc20", v["auc20"], "trans", v["trans"], "tips", v["tips"], "funnel", v["funnel"])
    print("KEEP", keep)


if __name__ == "__main__":
    main()
