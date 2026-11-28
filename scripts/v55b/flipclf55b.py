"""Phase 5.5b landing-face classification test (representation vs learner). Same planning-consistent inputs and the same held-out set as
scripts/v55b/pc55b.py (cache results/phase_5_5b/data/pc_cache.pt). Labels, lost candidates excluded:
  body  = landing face in the block body frame (6 classes; what the pc_face head predicts),
  rel   = landing face relative to the decision support face and the candidate frame RF: 0 stays down (no face change), 1 the top face goes
          down, 2-5 the lateral face whose decision-time normal (horizontal projection) points along +x / +y / -x / -y of RF (optimal one-to-one
          assignment of the four lateral faces to the four directions, so tilted decision states stay one-to-one with body faces).
Learner: sklearn HistGradientBoosting (class-balanced sample weights); hierarchical variant = P(face change) x P(rel | face change), the second
stage trained on face changes only. Reported on held-out face changes: landing face right (argmax), P(true face), flip AUROC; and the share of
held-out non-flips predicted to stay down.
  PYTHONPATH=src python scripts/v55b/flipclf55b.py [--cache ...] [--out results/phase_5_5b/analysis/flipclf]"""
import argparse, itertools, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from sklearn.ensemble import HistGradientBoostingClassifier

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v55"); sys.path.insert(0, "scripts/v55b")
import pc55b as PC
from pcan55b import auroc

DIRS = np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -1.0]])
OPP = {"+c0": "-c0", "-c0": "+c0", "+c1": "-c1", "-c1": "+c1", "+c2": "-c2", "-c2": "+c2"}


def normal(f):
    v = np.zeros(3); v[int(f[2])] = 1.0 if f[0] == "+" else -1.0; return v


def rel_map(y):
    """body face -> rel class for this candidate (and inverse)."""
    f0 = PC.face_of(y["R0"]); m = {f0: 0, OPP[f0]: 1}; lat = [f for f in PC.FACES if f not in m]; N = np.stack([(y["RF"].T @ (y["R0"] @ normal(f)))[:2] for f in lat])
    best = max(itertools.permutations(range(4)), key=lambda pm: sum(N[k] @ DIRS[pm[k]] for k in range(4)))     # tilted states: optimal one-to-one assignment
    for k, f in enumerate(lat):
        m[f] = 2 + best[k]
    assert sorted(m.values()) == list(range(6)), m
    return m


def labels(Y):
    keep = [i for i, y in enumerate(Y) if not y["lost"]]; body = np.array([PC.FACES.index(PC.face_of(Y[i]["Re"])) for i in keep]); maps = [rel_map(Y[i]) for i in keep]
    rel = np.array([maps[k][PC.FACES[body[k]]] for k in range(len(keep))]); return np.array(keep), body, rel, maps


def bal_w(y):
    c = np.bincount(y, minlength=6).astype(float); w = np.where(c > 0, len(y) / (np.maximum(c, 1) * (c > 0).sum()), 0); return w[y]


def fit(X, y, seed=0):
    m = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.08, max_leaf_nodes=31, l2_regularization=1.0, early_stopping=False, random_state=seed); m.fit(X, y, sample_weight=bal_w(y)); return m


def full_probs(m, X):
    P = np.zeros((len(X), 6)); P[:, m.classes_] = m.predict_proba(X); return P


def evaluate(Pbody, body, flip, name):
    i = np.where(flip)[0]; j = np.where(~flip)[0]; am = Pbody.argmax(1); return dict(name=name, n_flip=int(len(i)), n_nonflip=int(len(j)), flip_face_right=float(np.mean(am[i] == body[i])), flip_p_true_med=float(np.median(Pbody[i, body[i]])), nonflip_face_right=float(np.mean(am[j] == body[j])))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", default="results/phase_5_5b/data/pc_cache.pt"); ap.add_argument("--out", default="results/phase_5_5b/analysis/flipclf"); a = ap.parse_args(); t0 = time.time()
    C = torch.load(a.cache, weights_only=False); Xt, Yt, Xv, Yv = C["Xt"], C["Yt"], C["Xv"], C["Yv"]
    rz = max(abs(abs(float(y["RF"][2, 2])) - 1) for y in Yt[:2000]); print("RF z deviation from world z (max over 2000):", rz, flush=True)
    kt, bt, rt, _ = labels(Yt); kv, bv, rv, mv = labels(Yv); Xt, Xv = Xt[kt], Xv[kv]; ft = rt != 0; fv = rv != 0
    print(f"train {len(kt)} (face changes {ft.sum()}), held-out {len(kv)} (face changes {fv.sum()}); rel class counts train {np.bincount(rt, minlength=6).tolist()} held-out {np.bincount(rv, minlength=6).tolist()}", flush=True)
    to_body = lambda Prel: np.stack([[Prel[k, mv[k][f]] for f in PC.FACES] for k in range(len(Prel))])
    out = dict(n_train=int(len(kt)), n_train_flip=int(ft.sum()), n_val=int(len(kv)), n_val_flip=int(fv.sum()), rel_counts_train=np.bincount(rt, minlength=6).tolist(), rel_counts_val=np.bincount(rv, minlength=6).tolist(), rf_z_dev=rz, results=[])
    m = fit(Xt, bt); Pb = full_probs(m, Xv); r = evaluate(Pb, bv, fv, "HGB, body-face label"); r["flip_auroc"] = auroc([1 - Pb[k, PC.FACES.index(PC.face_of(Yv[kv[k]]["R0"]))] for k in range(len(kv))], fv); out["results"].append(r); print(r, flush=True)
    m = fit(Xt, rt); Pr = full_probs(m, Xv); r = evaluate(to_body(Pr), bv, fv, "HGB, relative label"); r["flip_auroc"] = auroc(1 - Pr[:, 0], fv); out["results"].append(r); print(r, flush=True)
    mf = fit(Xt, ft.astype(int)); pf = np.zeros(len(Xv)); pf[:] = mf.predict_proba(Xv)[:, list(mf.classes_).index(1)]
    md = fit(Xt[ft], rt[ft]); Pd = full_probs(md, Xv); Pd[:, 0] = 0; Pd /= np.maximum(Pd.sum(1, keepdims=True), 1e-9); Ph = Pd * pf[:, None]; Ph[:, 0] = 1 - pf
    r = evaluate(to_body(Ph), bv, fv, "HGB, hierarchical relative (P(change) x P(face | change))"); r["flip_auroc"] = auroc(pf, fv); r["direction_right_given_flip"] = float(np.mean(Pd[fv].argmax(1) == rv[fv])); out["results"].append(r); print(r, flush=True)
    Pb2 = full_probs(fit(Xt[ft], bt[ft]), Xv); out["body_direction_right_given_flip"] = float(np.mean(Pb2[fv].argmax(1) == bv[fv]))
    out["rel_majority_direction_given_flip"] = float(np.mean(rv[fv] == np.bincount(rt[ft], minlength=6).argmax())); out["wall_s"] = time.time() - t0
    print("given flip: body-label direction right", out["body_direction_right_given_flip"], "| majority rel class", out["rel_majority_direction_given_flip"], flush=True)
    Path(a.out + ".json.tmp").write_text(json.dumps(out, indent=1)); os.replace(a.out + ".json.tmp", a.out + ".json"); print("FLIPCLF_DONE", time.time() - t0, flush=True)


if __name__ == "__main__":
    main()
