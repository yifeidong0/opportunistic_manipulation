"""Phase 3.4 offline diagnostic (exploratory, no new episodes): can a success model trained on DEV outcomes rank configurations on TEST better than
the frozen world-model score? Features per (task, configuration): configuration one-hot (24), task-type one-hot, and the world model's imagined
quantities from the scorer (start error, predicted error after 1 and 2 imagined decisions, ensemble spread, predicted slip, reach of the controller's
proposals, pick-up prior). L2 logistic regression (numpy). Trained on the 640 dev episodes (+ the 192 seed-1 replicate episodes); evaluated on the
executed block-A test configurations (within-task AUC, same protocol as the frozen score). Variants: prior only (configuration + task type), WM
features only, both. -> appends a section to RESULTS via summary_34.json key 'offline_outcome'.
  python3 scripts/v34/outcome34.py"""
import json, sys
import numpy as np
sys.path.insert(0, "scripts/v34")
from lib34 import ACQ, BYID, CID, RES, J, admissible, exec_id, load_outcomes, load_scores, reach, tasks
from stats34 import auc_within

STR = ["pos", "yaw", "face", "pose_yaw", "pose_face"]


def feats(t, c, S, kind):
    v = S[t["id"]][c]; s = v[0]; d1 = s.get("d1") or {}; d2 = s.get("d2") or d1; f = []
    if kind in ("prior", "both"):
        f += [float(c == k) for k in CID] + [float(t["strat"] == k or (k == "face" and t["strat"] == "pose_face")) for k in STR]
    if kind in ("wm", "both"):
        e0 = float(s["e0"]); f += [e0, d1.get("e_mean", e0), d1.get("e_std", 0.0), d2.get("e_mean", e0), d2.get("e_std", 0.0), float(d1.get("slip_mm", 0.0)), reach(v), ACQ[BYID[c]["grasp_id"]], d2.get("e_mean", e0) / max(e0, 1e-6)]
    return f


def fit(X, y, l2=1.0, iters=200):
    X = np.asarray(X, float); y = np.asarray(y, float); mu = X.mean(0); sd = X.std(0) + 1e-9; Z = np.c_[np.ones(len(X)), (X - mu) / sd]; b = np.zeros(Z.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Z @ b)); W = p * (1 - p); H = Z.T @ (Z * W[:, None]) + l2 * np.eye(len(b)); g = Z.T @ (y - p) - l2 * b; b = b + np.linalg.solve(H, g)
    return lambda Xn: 1 / (1 + np.exp(-(np.c_[np.ones(len(Xn)), (np.asarray(Xn, float) - mu) / sd] @ b)))


def main():
    S, _ = load_scores([0]); Od = load_outcomes("dev"); Or = load_outcomes("dev_a1_s1"); Ot = load_outcomes("test"); SEL = json.load(open(RES / "selections_main.json")); Td = tasks("dev"); out = {}
    Tt = {t["id"]: t for t in tasks("test")}; A = [tid for tid, s in SEL["per_task"].items() if Tt[tid].get("block") == "A" and tid not in SEL.get("missing", [])]
    for kind in ("prior", "wm", "both"):
        X, y = [], []
        for t in Td:
            for c in CID:
                if admissible(t, c) and t["id"] in S and c in S[t["id"]]:
                    for O_ in (Od, Or):
                        x = O_.get(exec_id(t["id"], c))
                        if x is not None:
                            X.append(feats(t, c, S, kind)); y.append(int(x["success"]))
        model = fit(X, y); rows = []
        for tid in A:
            C = sorted({c for c in SEL["per_task"][tid].values()}); C = [c for c in C if exec_id(tid, c) in Ot and c in S[tid]]
            if len(C) >= 2:
                pr = model([feats(Tt[tid], c, S, kind) for c in C]); rows.append((list(-pr), [int(Ot[exec_id(tid, c)]["success"]) for c in C]))
        a, n, aw = auc_within(rows); out[kind] = dict(auc=a, n=n, auc_w=aw, train=len(y))
        print(kind, "train", len(y), "test within-task AUC", round(a, 3), "pair-weighted", round(aw, 3), "over", n, "informative tasks")
    rows = []
    for tid in A:
        C = sorted({c for c in SEL["per_task"][tid].values()}); C = [c for c in C if exec_id(tid, c) in Ot and c in S[tid]]
        if len(C) >= 2:
            rows.append(([J(S[tid][c], SEL["variant"], BYID[c]["grasp_id"]) for c in C], [int(Ot[exec_id(tid, c)]["success"]) for c in C]))
    a, n, aw = auc_within(rows); out["frozen_wm_score"] = dict(auc=a, n=n, auc_w=aw); print("frozen WM score", round(a, 3), round(aw, 3), n)
    # unbiased check on the independent crossed test subset (every admissible configuration executed on 24 test tasks)
    TC = json.load(open(RES / "selections_testcross.json"))["tasks"] if (RES / "selections_testcross.json").exists() else []
    if TC:
        for kind in ("prior", "wm", "both"):
            X, y = [], []
            for t in Td:
                for c in CID:
                    if admissible(t, c) and t["id"] in S and c in S[t["id"]]:
                        for O_ in (Od, Or):
                            x = O_.get(exec_id(t["id"], c))
                            if x is not None:
                                X.append(feats(t, c, S, kind)); y.append(int(x["success"]))
            model = fit(X, y); rows = []
            for tid in TC:
                C = [c for c in CID if admissible(Tt[tid], c) and exec_id(tid, c) in Ot and c in S[tid]]
                pr = model([feats(Tt[tid], c, S, kind) for c in C]); rows.append((list(-pr), [int(Ot[exec_id(tid, c)]["success"]) for c in C]))
            a, n, aw = auc_within(rows); out["cross_" + kind] = dict(auc=a, n=n, auc_w=aw)
            top = [r[1][int(np.argmin(r[0]))] for r in rows]; out["cross_" + kind]["top1"] = float(np.mean(top))
            print("crossed subset", kind, "AUC", round(a, 3), "pair-weighted", round(aw, 3), "top-1 success", round(float(np.mean(top)), 3), "over", n, "informative of", len(rows))
        rows = [([J(S[tid][c], SEL["variant"], BYID[c]["grasp_id"]) for c in CID if admissible(Tt[tid], c)], [int(Ot[exec_id(tid, c)]["success"]) for c in CID if admissible(Tt[tid], c)]) for tid in TC]
        a, n, aw = auc_within(rows); top = [r[1][int(np.argmin(r[0]))] for r in rows]; out["cross_frozen"] = dict(auc=a, n=n, auc_w=aw, top1=float(np.mean(top)))
        print("crossed subset frozen WM score AUC", round(a, 3), round(aw, 3), "top-1", round(float(np.mean(top)), 3))
    summ = json.load(open(RES / "summary_34.json")); summ["offline_outcome"] = out; json.dump(summ, open(RES / "summary_34.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
