"""Phase 3.5 skill outcome model O35: bootstrap ensemble of L2 logistic regressions on geometry features (feat35) predicting, for a tip35 attempt,
P(settled face change), P(complete sequence), P(contact loss) and the expected duration (ticks, linear). Training records: GB play teacher branches
(parent-grouped by scene) + smoke t35d skill attempts (grouped by object). Held-out estimate: leave-one-object-out. Writes
results/phase_3_5/models/o35.json (weights, normalisation, held-out metrics, calibration bins).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v35/o35.py [--no-smoke]"""
import argparse, glob, json, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.phase35.feat35 import features, NAMES

D = Path("docs/cross_effector_wm_3_5"); OUT = Path("results/phase_3_5/models"); OUT.mkdir(parents=True, exist_ok=True)


def logit_fit(X, y, l2=1.0, iters=300):
    w = np.zeros(X.shape[1] + 1); Xb = np.c_[X, np.ones(len(X))]
    for _ in range(iters):
        p = 1 / (1 + np.exp(-Xb @ w)); g = Xb.T @ (p - y) / len(y) + l2 * np.r_[w[:-1], 0] / len(y); Hs = (Xb * (p * (1 - p))[:, None]).T @ Xb / len(y) + l2 * np.diag(np.r_[np.ones(X.shape[1]), 0]) / len(y) + 1e-6 * np.eye(len(w))
        w -= np.linalg.solve(Hs, g)
    return w


def auc(y, s):
    y = np.asarray(y); s = np.asarray(s); P = s[y == 1]; N = s[y == 0]
    if len(P) == 0 or len(N) == 0:
        return float("nan")
    return float(((P[:, None] > N[None]).mean() + 0.5 * (P[:, None] == N[None]).mean()))


def rows_play():
    out = []; SM = json.load(open(D / "MANIFEST_35_smoke.json"))
    for f in sorted(glob.glob("results/phase_3_5/play/GB/s1/*/rec_*.json")):
        I = json.load(open(Path(f).parent / "index.json")); ctx = Path(f).parent.name
        for r in json.load(open(f)):
            if r.get("branch_source") != "teacher":
                continue
            sc = I["scenes"][r["scene"]] if r["scene"] < len(I["scenes"]) else None; boxes = (sc or {}).get("fixtures", [])
            q0 = r["graph"]["q0"]; qs = [q0[1], q0[2], q0[3], q0[0]]; qg = r["graph"]["q_goal"]; qg = [qg[1], qg[2], qg[3], qg[0]]
            task = dict(asset=I["manifest"]["object_spec"]["name"], q_start_xyzw=qs, q_goal_xyzw=qg, p_goal_xy=None, origin_xy=r["graph"]["p0"][:2], boxes=[dict(b, type="box") for b in boxes], d_cm=0.0)
            o = r["skill"]["outcome"] or {}; ev = r["skill"]["events"]
            out.append(dict(group=f"play:{ctx}:{r['scene']}", obj=task["asset"], x=features(task, I["manifest"]["tool"], I["manifest"]["grasp_id"], r["params"]), face=int(bool(o.get("face_changed"))), complete=int(bool(r["skill"]["complete_sequence"])), loss=int(any(e.get("ev") == "recover" for e in ev)), ticks=float(r["effect"]["ticks"]), src="play"))
    return out


def rows_smoke():
    out = []; SM = {t["id"]: t for t in json.load(open(D / "MANIFEST_35_smoke.json"))["trials"]}
    for f in sorted(glob.glob("results/phase_3_5/eval/smoke/t35d/*.json")):
        r = json.load(open(f)); sk = (r.get("planner") or {}).get("skill")
        if not sk or sk.get("attempts", 0) == 0 or r["id"] not in SM:
            continue
        o = sk.get("outcome") or {}; ev = sk.get("events", []); t = SM[r["id"]]
        out.append(dict(group=f"smoke:{t['asset']}", obj=t["asset"], x=features(t, r["tool"], r["grasp_id"]), face=int(bool(o.get("face_changed"))), complete=int(any(e.get("ev") == "release" for e in ev)), loss=int(any(e.get("ev") == "recover" for e in ev)), ticks=float(r.get("skill_ticks", 0)), src="smoke"))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--no-smoke", action="store_true"); ap.add_argument("--members", type=int, default=5); ap.add_argument("--l2", type=float, default=2.0); a = ap.parse_args()
    rows = rows_play() + ([] if a.no_smoke else rows_smoke()); print(len(rows), "rows", sum(r["src"] == "play" for r in rows), "play", sum(r["src"] == "smoke" for r in rows), "smoke", flush=True)
    if len(rows) < 30:
        print("too few rows"); return
    X = np.array([r["x"] for r in rows], float); mu = X.mean(0); sd = X.std(0) + 1e-6; Z = (X - mu) / sd; objs = sorted({r["obj"] for r in rows}); rng = np.random.default_rng(0); res = dict(names=NAMES, mu=mu.tolist(), sd=sd.tolist(), n=len(rows), heads={}, loo={})
    for head in ("face", "complete", "loss"):
        y = np.array([r[head] for r in rows], float); res["heads"][head] = dict(rate=float(y.mean()))
        W = []
        for m in range(a.members):
            idx = rng.integers(0, len(y), len(y)); W.append(logit_fit(Z[idx], y[idx], a.l2).tolist())
        res["heads"][head]["w"] = W
        # leave-one-object-out
        s_all = np.zeros(len(y)); 
        for o in objs:
            te = np.array([r["obj"] == o for r in rows]); tr = ~te
            if tr.sum() < 20 or te.sum() == 0:
                continue
            w = logit_fit(Z[tr], y[tr], a.l2); s_all[te] = 1 / (1 + np.exp(-(np.c_[Z[te], np.ones(te.sum())] @ w)))
        bins = defaultdict(lambda: [0, 0])
        for p, t in zip(s_all, y):
            b = min(int(p * 5), 4); bins[b][0] += t; bins[b][1] += 1
        res["loo"][head] = dict(auc=auc(y, s_all), brier=float(np.mean((s_all - y) ** 2)), base_brier=float(np.mean((y.mean() - y) ** 2)), calibration={f"{b / 5:.1f}-{(b + 1) / 5:.1f}": [int(v[0]), int(v[1])] for b, v in sorted(bins.items())})
        print(head, "rate %.3f" % y.mean(), "LOO AUC %.3f" % res["loo"][head]["auc"], "Brier %.3f vs base %.3f" % (res["loo"][head]["brier"], res["loo"][head]["base_brier"]), flush=True)
    yt = np.array([r["ticks"] for r in rows], float); Zb = np.c_[Z, np.ones(len(Z))]; wt = np.linalg.solve(Zb.T @ Zb + 1.0 * np.eye(Zb.shape[1]), Zb.T @ yt); res["heads"]["ticks"] = dict(w=wt.tolist(), mean=float(yt.mean()))
    res["generated"] = time.strftime("%Y-%m-%d %H:%M CET"); tmp = OUT / "o35.tmp.json"; tmp.write_text(json.dumps(res)); tmp.replace(OUT / "o35.json"); print("saved", OUT / "o35.json")


if __name__ == "__main__":
    main()
