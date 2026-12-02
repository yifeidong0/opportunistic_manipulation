"""Phase 6.2 Table II ranking columns (E2.3; docs/cross_effector_wm_6_2/EXECUTION_62.md): how well each model ORDERS the candidates of one
recorded decision by their goal cost, on the same rows as scripts/v61/evalood61.py (in-domain validation roots of the training cells and the
frozen OOD candidate sets results/phase_6_1/oodeval).
Decision group = all recorded candidates of one teacher decision (collected with --rank-all, so every candidate was simulated from the same
snapshot). True goal cost J_true = rank55.cost_np of the simulated settled outcome (rotation error to the goal; reposition 2 x position error
(cm) + max(rot - 45, 0); repose rot + staged 2 x position; + 180 x loss). Predicted goal cost J_pred = the same function of the model's
representative prediction (evalood61.predict: dit57.plan_dict of 8 samples; flow-matching models via fm62.fm_sample; per-step models rolled out
as at planning time) with the loss term 180 x p_lost. Per group with >= 2 candidates and non-constant J_true:
  spearman   Spearman rank correlation of J_pred and J_true (ties averaged)
  regret     J_true[argmin J_pred] - min J_true   (cost units: deg / weighted cm)
  top1       J_true[argmin J_pred] <= min J_true + 5
  random     mean J_true - min J_true (expected regret of a uniformly random choice; model-independent reference)
Aggregates per suite: groups, mean / median spearman, mean / median regret, top1 rate, random-choice regret.
Inputs: rows and groups are rebuilt from the record directories in batches of --batch directories (bounded memory; per-batch metrics in\n<out>/parts/bNNN.json, so a killed run resumes at the next unfinished batch); models from --models-dir; geometry table --geo.
  OPLAY_DEVICE=cuda PYTHONPATH=src python scripts/v62/rank62.py --models O62m_s0,F62m_s0,P62_l1dit_s0,P62_l1mlp_s0 \
      --models-dir results/phase_6_2/models_ws --geo results/phase_6_2/geom61_ws.npz --out results/phase_6_2/rank
  -> <out>/parts/bNNN.json, <out>/<model>.json, <out>/summary.md"""
import argparse, glob, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
from scipy.stats import spearmanr

for p in ("src", "scripts/v55", "scripts/v55b", "scripts/v57", "scripts/v58", "scripts/v61", "scripts/v62"):
    sys.path.insert(0, p)
import evalood61 as EO
import pc55b as PC
import rank55 as RK
import train61 as T61

SUITES = ("in_domain_v3", "unseen_combination", "heldout_physics", "ood_tool", "ood_object")


def cell_groups(cell_dir, cell, keep_root):
    """evalood61.rows_of plus the decision groups: rows (X, Y, meta, A, nominal, suite) and per group (suite, goal, face_now, row offsets)."""
    fx = {}; ok = {}
    for f in glob.glob(str(cell_dir / "*" / "T61" / "root_*.json")):
        if f.endswith("_goal.json"):
            continue
        R = json.loads(Path(f).read_text()); t = Path(f).parent.parent.name; v = ((R.get("phase61") or {}).get("variant") or {})
        fx[(t, int(R["root"]))] = v.get("fixture", {}).get("kind", "none"); s = keep_root(t, int(R["root"]), R)
        if s in SUITES:
            ok[(t, int(R["root"]))] = s
    if not ok:
        return None
    G, X, Y = PC.build([str(cell_dir)], "any"); rows = ([], [], [], [], [], []); byg = {}
    for i, y in enumerate(Y):
        k = (y["task"], int(y["root"]))
        if k not in ok:
            continue
        g = G.groups[y["g"]]; j = int(y["j"]); f = fx.get(k, "none"); n = len(rows[0])
        rows[0].append(X[i]); rows[1].append(y); rows[2].append((EO.CELL[cell]["system"], EO.CELL[cell]["grasp"], f if f != "none" else "rail10", cell))
        rows[3].append(np.asarray(g["A"][j], np.float32)); rows[4].append(bool(g["nominal"][j])); rows[5].append(ok[k])
        byg.setdefault(y["g"], dict(suite=ok[k], goal=g["goal"], face_now=g["face_now"], idx=[]))["idx"].append(n)
    return rows, [v for v in byg.values() if len(v["idx"]) >= 2]


def dirs_all():
    ver = lambda R: ((R.get("phase61") or {}).get("variant") or {}).get("collection_version", "v1")
    val = lambda c: (lambda t, r, R: ("in_domain_v3" if ver(R) == "v3" else None) if int(hashlib.sha256(f"{c}|{t}|{r}".encode()).hexdigest(), 16) % 32 == 7 else None)
    dirs = [(d, val(d.name)) for d in sorted(EO.REC.iterdir())] + [(d, lambda t, r, R: ((R.get("phase61") or {}).get("splits") or {}).get("suite")) for d in sorted(EO.OOD.iterdir())]
    if os.environ.get("RANK62_SMOKE"):                                                                # smoke test: a few record and OOD directories only
        n = int(os.environ["RANK62_SMOKE"]); dirs = dirs[:n] + [x for x in dirs if "oodeval" in str(x[0])][:n]
    return dirs


def build_batch(dirs):
    acc = ([], [], [], [], [], []); groups = []
    for d, keep in dirs:
        o = cell_groups(d, d.name, keep)
        if o:
            rows, gs = o; base = len(acc[0]); [a.extend(b) for a, b in zip(acc, rows)]
            for g in gs:
                g["idx"] = [base + k for k in g["idx"]]; groups.append(g)
    if not acc[0]:
        return None
    return dict(X=np.stack(acc[0]).astype(np.float32), Y=acc[1], meta=acc[2], A=np.stack(acc[3]), nominal=np.array(acc[4]), suite=np.array(acc[5]), groups=groups)


def group_metrics(R, P):
    """per suite: lists of spearman / regret / top1 (model) or random-choice regret (P None), one entry per scored group."""
    acc = {s: dict(sp=[], reg=[], top=[], rnd=[]) for s in SUITES}
    for g in R["groups"]:
        idx = np.asarray(g["idx"]); Y = [R["Y"][k] for k in idx]
        Jt = RK.cost_np(np.stack([y["ce"] for y in Y]), np.stack([y["Re"] for y in Y]), g["goal"], g["face_now"], np.array([float(y["lost"]) for y in Y]))
        if np.ptp(Jt) < 1e-9:
            continue
        a = acc[g["suite"]]
        if P is None:
            a["rnd"].append(float(Jt.mean() - Jt.min())); continue
        Jp = RK.cost_np(P["com_r"][idx], P["R_r"][idx], g["goal"], g["face_now"], P["p_lost"][idx]); k = int(np.argmin(Jp))
        a["reg"].append(float(Jt[k] - Jt.min())); a["top"].append(float(Jt[k] <= Jt.min() + 5.0))
        r = spearmanr(Jp, Jt).correlation; a["sp"].append(float(r) if np.isfinite(r) else 0.0)
    return acc


def aggregate(parts):
    f = lambda v, fn: None if not v else round(float(fn(v)), 4)
    out = {}
    for tag in parts[0]:
        acc = {s: dict(sp=[], reg=[], top=[], rnd=[]) for s in SUITES}
        for P in parts:
            for s in SUITES:
                for k in acc[s]:
                    acc[s][k] += P[tag][s][k]
        out[tag] = {s: dict(groups=len(a["rnd"]) if tag == "random" else len(a["reg"]), spearman_mean=f(a["sp"], np.mean), spearman_median=f(a["sp"], np.median),
                            regret_mean=f(a["reg"], np.mean), regret_median=f(a["reg"], np.median), top1=f(a["top"], np.mean), random_regret_mean=f(a["rnd"], np.mean)) for s, a in acc.items()}
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--models", required=True); ap.add_argument("--models-dir", default="results/phase_6_2/models")
    ap.add_argument("--geo", default=None); ap.add_argument("--out", default="results/phase_6_2/rank"); ap.add_argument("--batch", type=int, default=100); a = ap.parse_args()
    if a.geo:
        T61.GEO = Path(a.geo)
    os.environ["EVALOOD_MODELS"] = a.models_dir; out = Path(a.out); (out / "parts").mkdir(parents=True, exist_ok=True)
    dev = os.environ.get("OPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"); tags = a.models.split(","); dirs = dirs_all(); t0 = time.time()
    nb = (len(dirs) + a.batch - 1) // a.batch
    for b in range(nb):                                                                               # batches of record directories: bounded memory, resumable per batch
        f = out / "parts" / f"b{b:03d}.json"
        if f.exists():
            continue
        R = build_batch(dirs[b * a.batch:(b + 1) * a.batch]); M = {"random": group_metrics(R, None) if R else {s: dict(sp=[], reg=[], top=[], rnd=[]) for s in SUITES}}
        for tag in tags:
            M[tag] = group_metrics(R, EO.predict(tag, R, dev)) if R else {s: dict(sp=[], reg=[], top=[], rnd=[]) for s in SUITES}
        t = Path(str(f) + ".tmp"); t.write_text(json.dumps(dict(dirs=[str(d) for d, _ in dirs[b * a.batch:(b + 1) * a.batch]], groups=len(R["groups"]) if R else 0, metrics=M))); os.replace(t, f)
        print(f"[rank62] batch {b + 1} / {nb} done, {len(R['groups']) if R else 0} groups, {time.time() - t0:.0f} s", flush=True); del R
    parts = [json.loads(f.read_text())["metrics"] for f in sorted((out / "parts").glob("b*.json"))]; res = aggregate(parts)
    for tag, M in res.items():
        t = out / f"{tag}.json.tmp"; t.write_text(json.dumps(dict(model=tag, **M), indent=1)); os.replace(t, out / f"{tag}.json")
    lines = [f"Table II ranking columns, {time.strftime('%Y-%m-%d %H:%M')}, scripts/v62/rank62.py (models {a.models_dir}, geometry {T61.GEO}; {len(parts)} batches)"]
    for s in SUITES:
        lines += [f"\n### {s}: {res['random'][s]['groups']} decision groups (random-choice regret {res['random'][s]['random_regret_mean']})\n",
                  "| Model | Spearman rho mean | median | Regret mean | median | Top-1 (within 5) |", "|---|---|---|---|---|---|"]
        for tag in tags:
            m = res[tag][s]; lines.append(f"| {tag} | {m['spearman_mean']} | {m['spearman_median']} | {m['regret_mean']} | {m['regret_median']} | {m['top1']} |")
    t = out / "summary.md.tmp"; t.write_text("\n".join(lines) + "\n"); os.replace(t, out / "summary.md"); print((out / "summary.md").read_text()); print("RANK62_DONE", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
