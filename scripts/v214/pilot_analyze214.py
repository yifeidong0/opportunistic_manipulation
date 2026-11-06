"""Gt pilot keep rule (DESIGN transfer.pilot): per setting (window x ranking), paired Gt - G0c differences on development seeds 11-12 over the 6
pilot contexts: distinct-node AUC at 20 % of the budget (the rule), nodes at 5/10/20 %, final nodes and face changes, and the transfer funnel.
Keep: the highest mean AUC@20 %; ties -> descriptor, 10 %. -> results/phase_2_14/pilot/summary_pilot.json
  python scripts/v214/pilot_analyze214.py"""
import json
from pathlib import Path

import numpy as np

D = json.load(open("results/phase_2_14/DESIGN_214.json")); CT = ["T0-O0-i", "T0-O1-ii", "T0-O2-iii", "T1-O1-iii", "T1-O2-i", "T1-O3-ii"]; GRID = [0.05, 0.1, 0.2]


def curve(d):
    f = d / "index.json"
    if not f.exists() or json.loads(f.read_text()).get("status") != "COMPLETE":
        return None
    B = 12000; E = sorted([e for e in json.loads((d / "graph.json").read_text())["edges"] if e["charged_after"] <= B], key=lambda e: e["charged_after"]); nodes = set(); c = []
    for e in E:
        nodes.add(e["src"]["key"]); nodes.add(e["dst"]["key"]); c.append((e["charged_after"], len(nodes)))
    at = lambda g: next((v for t, v in reversed(c) if t <= g * B), 0); pts = [at(g) for g in np.linspace(0.02, 0.2, 10)]
    tr = []
    for i in range(len(json.loads(f.read_text())["scenes"])):
        p = d / f"trace_{i:05d}.json"
        if p.exists():
            tr += json.loads(p.read_text())
    mp = [m for t in tr for m in t.get("mapped", [])]; gm = [e for e in E if e["family"] == "gmap"]
    return dict(auc20=float(np.mean(pts)), at={str(g): at(g) for g in GRID}, nodes=len(nodes), tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in E), funnel=dict(retrieved=len(mp), inst=sum(bool(m["inst"]) for m in mp), ik=sum(bool(m.get("ik")) for m in mp), selected=sum(bool(m.get("selected")) for m in mp), executed=sum(bool(m["executed"]) for m in mp), displaced=sum(bool(m.get("displaced")) for m in mp), new_node=sum(e["dst"]["key"] != e["src"]["key"] for e in gm), face_change=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in gm)))


def main():
    out = {}
    for W in (1200, 2400):
        for R in ("predictor", "descriptor"):
            tag = f"w{W}_{R}"; d = []; fun = {}
            for s in (11, 12):
                for c in CT:
                    g = curve(Path(f"results/phase_2_14/pilot/{tag}/Gt/s{s}/{c}")); b = curve(Path(f"results/phase_2_14/dev/G0c/s{s}/{c}"))
                    if g and b:
                        d.append(dict(auc20=g["auc20"] - b["auc20"], **{f"n@{k}": g["at"][k] - b["at"][k] for k in g["at"]}, nodes=g["nodes"] - b["nodes"], tips=g["tips"] - b["tips"]))
                        for k, v in g["funnel"].items():
                            fun[k] = fun.get(k, 0) + v
            if d:
                out[tag] = dict(n=len(d), **{k: round(float(np.mean([x[k] for x in d])), 3) for k in d[0]}, funnel=fun)
    keep = max(out, key=lambda t: (out[t]["auc20"], t.endswith("descriptor"), t.startswith("w1200"))) if out else None
    Path("results/phase_2_14/pilot/summary_pilot.json").write_text(json.dumps(dict(settings=out, keep=keep), indent=1)); print(json.dumps(out, indent=1)); print("KEEP", keep)


if __name__ == "__main__":
    main()
