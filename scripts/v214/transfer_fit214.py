"""Fit the Phase 2.14 cold-start transfer predictor on development data: the Phase 2.13 G1 mapped-edge logs (seeds 1-3, 27 contexts). For every
retrieved mapped edge that was executed: features from the source edge (frozen source graph), the destination decision state (trace node key and
the path record of that decision) and the context descriptors; label = the executed branch reached a node different from its source or made a
settled face change. Frozen to results/phase_2_14/transfer/predictor.json (+ docs copy) before the Gt pilot; never refitted on 2.14 data.
  python scripts/v214/transfer_fit214.py"""
import json, sys
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.graph213.graph_store import ctx_distance
from opportunistic_play.graph214.transfer import FEATURES, features, fit_logistic

D13 = json.load(open("results/phase_2_13/DESIGN_213.json")); ROOT = Path("results/phase_2_13/play/G1")


def main():
    X, y, meta = [], [], []; graphs = {}
    for sd in sorted(ROOT.glob("s*")):
        for cd in sorted(sd.glob("*")):
            idx = cd / "index.json"
            if not idx.exists() or json.loads(idx.read_text()).get("status") != "COMPLETE":
                continue
            I = json.loads(idx.read_text()); ctx = D13["contexts"][cd.name]; G = json.loads((cd / "graph.json").read_text()); own = {e["eid"]: e for e in G["edges"]}
            by_dec = {}
            for e in G["edges"]:
                by_dec.setdefault((e["scene"], e["decision"]), []).append(e)
            for i, sc in enumerate(I["scenes"]):
                tf = cd / f"trace_{i:05d}.json"
                if not tf.exists():
                    continue
                nodes = {p["decision"]: p["node"] for p in sc.get("path", [])}
                for t in json.loads(tf.read_text()):
                    node = nodes.get(t["decision"])
                    if node is None:
                        continue
                    for mp in t.get("mapped", []):
                        if not mp.get("executed"):
                            continue
                        src_ctx = mp["eid"].split(":")[0]
                        if src_ctx not in graphs:
                            gp = sd / src_ctx / "graph.json"; graphs[src_ctx] = {e["eid"]: e for e in json.loads(gp.read_text())["edges"]} if gp.exists() else {}
                        e = graphs[src_ctx].get(mp["eid"])
                        if e is None:
                            continue
                        ex = next((z for z in by_dec.get((i, t["decision"]), []) if z.get("mapped_from") == mp["eid"]), None)
                        if ex is None:
                            continue
                        so = D13["contexts"][src_ctx]["desc"]["obj"]; do = ctx["desc"]["obj"]; dist = ctx_distance(D13["contexts"][src_ctx]["desc"], ctx["desc"])["total"]
                        X.append(features(e, node, dist, max(so[:3]) / max(do[:3]), (so[3] + 1e-3) / (do[3] + 1e-3), mp.get("align"))); y.append(float(ex["labels"]["face_change"] or ex["dst"]["key"] != ex["src"]["key"])); meta.append(dict(ctx=cd.name, seed=sd.name, src=src_ctx))
    X = np.asarray(X); y = np.asarray(y); print("executed mapped edges", len(y), "useful rate", round(float(y.mean()), 3))
    rng = np.random.default_rng(0); idx = rng.permutation(len(y)); k = len(y) // 5; test = idx[:k]; train = idx[k:]                    # one held-out fifth for an honest AUC, then refit on all
    M = fit_logistic(X[train], y[train]); from opportunistic_play.graph214.transfer import _auc
    Z = (X[test] - np.asarray(M["mean"])) / np.asarray(M["std"]); p = 1 / (1 + np.exp(-(Z @ np.asarray(M["w"]) + M["b"]))); auc_test = _auc(p, y[test])
    dist_col = FEATURES.index("ctx_dist"); auc_desc = _auc(-X[test][:, dist_col], y[test])
    M = fit_logistic(X, y); M.update(auc_heldout_fifth=round(float(auc_test), 4), auc_descriptor_baseline_heldout=round(float(auc_desc), 4), source="Phase 2.13 G1 mapped-edge logs (seeds 1-3)", label="executed branch reached a different node or made a settled face change", fitted=__import__("time").strftime("%Y-%m-%d %H:%M CET"))
    out = Path("results/phase_2_14/transfer/predictor.json"); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(M, indent=1)); Path("docs/cross_effector_wm_2_14/PREDICTOR_214.json").write_text(json.dumps(M, indent=1))
    print("fit", {k: M[k] for k in ("n", "base_rate", "auc", "auc_heldout_fifth", "auc_descriptor_baseline_heldout", "loglik", "loglik_null")}); print("weights", dict(zip(FEATURES, M["w"])))


if __name__ == "__main__":
    main()
