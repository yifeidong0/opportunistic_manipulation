"""Paired summary of Phase 2.10 controllers on one manifest, from the trial files on disk.
  python scripts/v210/summary.py --manifest dev --ctrl base29 tw twm [--ref base29] [--json out.json]
Success rate over valid trials (invalid starts excluded from both sides of a pair), by family, fixture count and rotation kind; paired difference to
--ref on trials both controllers finished, with a 95 % bootstrap interval resampling target objects (clusters), 2000 draws, seed 0."""
import argparse, json
from collections import defaultdict
from pathlib import Path

import numpy as np


def load(root, ctrl, man, light=False):
    """Trial records of one controller and manifest; light=True drops the per-tick log and planner trace (memory: a full official set is several GB)."""
    d = Path(root) / ctrl / man; out = {}
    for f in d.glob("*.json"):
        try:
            r = json.loads(f.read_text())
        except Exception:
            continue
        r["invalid_start"] = bool((not r["settled"]) or r["drifted"] or (r.get("q_goal") is not None and r["eR0"] < 45.0) or (r.get("p_goal") is not None and r["ep0"] < 0.075))   # current rule (eval210.invalid_start), re-scored for records made before 18:12
        if light:
            r.pop("log", None); r.pop("trace", None)
        out[r["id"]] = r
    return out


def boot(pairs, n=2000, seed=0):
    """pairs: list of (cluster, a, b) with a, b in {0,1}; returns mean(a - b) and 95 % interval over clusters."""
    if not pairs:
        return 0.0, (0.0, 0.0)
    rng = np.random.default_rng(seed); C = defaultdict(list)
    for c, a, b in pairs:
        C[c].append(a - b)
    keys = list(C); D = [np.array(C[k], float) for k in keys]; est = float(np.concatenate(D).mean()); B = []
    for _ in range(n):
        idx = rng.integers(len(keys), size=len(keys)); x = np.concatenate([D[i] for i in idx]); B.append(x.mean())
    return est, (float(np.percentile(B, 2.5)), float(np.percentile(B, 97.5)))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d; return (c - h, c + h)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--manifest", default="dev"); ap.add_argument("--ctrl", nargs="+", required=True); ap.add_argument("--ref", default=None); ap.add_argument("--root", default="results/oplay210/eval"); ap.add_argument("--json"); ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(); R_ = {c: load(a.root, c, a.manifest) for c in a.ctrl}; ref = a.ref or a.ctrl[0]; out = {}
    groups = lambda r: ["all", r["family"], f"{r['family']}|n{r['n_fix']}", f"n{r['n_fix']}"] + ([f"{r['family']}|{r['rot_kind']}"] if r.get("rot_kind") else [])
    for c, T in R_.items():
        g = defaultdict(lambda: [0, 0, 0]);
        for r in T.values():
            for k in groups(r):
                if r["invalid_start"]:
                    g[k][2] += 1
                else:
                    g[k][0] += int(r["success"]); g[k][1] += 1
        res = {k: dict(k=v[0], n=v[1], invalid=v[2], sr=(v[0] / v[1] if v[1] else None), ci=wilson(v[0], v[1])) for k, v in g.items()}
        if c != ref:
            common = [i for i in T if i in R_[ref] and not T[i]["invalid_start"] and not R_[ref][i]["invalid_start"]]
            for key in ["all"] + sorted({k for i in common for k in groups(T[i])} - {"all"}):
                P = [(T[i]["asset"], int(T[i]["success"]), int(R_[ref][i]["success"])) for i in common if key in groups(T[i])]
                if P:
                    est, ci = boot(P); res.setdefault(key, {})["paired"] = dict(n=len(P), k_var=sum(p[1] for p in P), k_ref=sum(p[2] for p in P), only_var=sum(p[1] > p[2] for p in P), only_ref=sum(p[2] > p[1] for p in P), diff=est, ci=ci)
        out[c] = res
    if not a.quiet:
        keys = ["all", "reorientation", "reposition", "repose", "n0", "n1", "n2", "reorientation|yaw90", "reorientation|yaw180", "reorientation|flip", "repose|flip"]
        print(f"{'ctrl':8s} " + " ".join(f"{k[:16]:>16s}" for k in keys))
        for c, res in out.items():
            print(f"{c:8s} " + " ".join(f"{(str(res[k]['k']) + '/' + str(res[k]['n'])) if k in res and 'n' in res[k] else '-':>16s}" for k in keys))
            if c != ref and "all" in res and "paired" in res["all"]:
                print(f"{'':8s} " + " ".join(f"{('%+.1f [%+.0f,%+.0f] %d/%d' % (100 * res[k]['paired']['diff'], 100 * res[k]['paired']['ci'][0], 100 * res[k]['paired']['ci'][1], res[k]['paired']['only_var'], res[k]['paired']['only_ref'])) if k in res and 'paired' in res[k] else '-':>16s}" for k in keys))
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
