"""Offline test of a predictor on practice records: rank quality on whole proposal sets. python scripts/p28_qs_eval.py [--params JSON] [--limit N] [--objects a,b]"""
import argparse, glob, json, random, time
import numpy as np
from scipy.spatial.transform import Rotation as R
from opportunistic_play.models.qs28 import simulate
from opportunistic_play.models.wm28 import object_tables, tool_tables
from opportunistic_play.objects import ObjectModel
ap = argparse.ArgumentParser(); ap.add_argument("--params", default="{}"); ap.add_argument("--limit", type=int, default=200); ap.add_argument("--roots", nargs="+", default=["results/oplay28/practice/p1"]); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--no-fix", action="store_true")
a = ap.parse_args(); params = json.loads(a.params); q = lambda x: R.from_quat(np.array(x)[[1, 2, 3, 0]]); To = {}; Tt = {}; G = {}; rng = random.Random(a.seed)
for f in sorted(p for r in a.roots for p in glob.glob(r + "/*/*/ds/effect_library.json")):
    d = f.rsplit("/", 1)[0]; o = f.split("/")[-4]; e = "ycb:" + f.split("/")[-3]
    for r in json.load(open(f))["records"]:
        g = r["graph"]
        if "q_goal" in g:
            G.setdefault((f, tuple(g["q0"])), []).append(r)
keys = sorted(k for k, v in G.items() if len(v) >= 6); rng.shuffle(keys); keys = keys[:a.limit]; out = []; t0 = time.time(); rows = []
for k in keys:
    f = k[0]; d = f.rsplit("/", 1)[0]; o = f.split("/")[-4]; e = "ycb:" + f.split("/")[-3]
    if o not in To:
        To[o] = object_tables(ObjectModel.from_spec(json.load(open(d + "/index.json"))["manifest"]["object_spec"]))
    if e not in Tt:
        Tt[e] = tool_tables(e)
    et = []; ep = []; en = None; ty = None
    for r in G[k]:
        g = r["graph"]; R0 = q(g["q0"]); R1 = q(g["q1"]); Rg = q(g["q_goal"]); Rm = R0.as_matrix(); com = np.array(g["p0"]) + Rm @ To[o]["com"]; th = {k2: (np.asarray(v) if isinstance(v, list) else v) for k2, v in r["theta"].items()}
        rv, dx, tou, tip, blk, jam = simulate(To[o], Tt[e], Rm, com, th, g["pre_p"], q(g["pre_q"]).as_matrix(), None if a.no_fix else (g["fix_c"], g["fix_h"]), params)
        Rp = R.from_rotvec(rv) * R0; et.append(np.degrees((Rg * R1.inv()).magnitude())); ep.append(np.degrees((Rg * Rp.inv()).magnitude())); en = np.degrees((Rg * R0.inv()).magnitude()); rv_t = (R1 * R0.inv()).as_rotvec()
        rows.append((np.linalg.norm(rv), np.linalg.norm(rv_t), rv[2], rv_t[2], float(tou), float(tip), float(blk), abs((Rg * R0.inv()).as_rotvec()[2]) / max(np.linalg.norm((Rg * R0.inv()).as_rotvec()), 1e-9)))
    et = np.array(et); ep = np.array(ep); p = int(np.argmin(ep)); out.append((et[p] - et.min(), et.mean() - et.min(), et[p] <= np.sort(et)[2], en - et[p], en - et.min(), en - et.mean(), np.corrcoef(np.argsort(np.argsort(ep)), np.argsort(np.argsort(et)))[0, 1] if ep.std() > 0 else 0.0, rows[-1][-1]))
O = np.array(out); W = np.array(rows); Y = O[:, 7] > 0.9
print(f"{len(O)} states, {len(W)} primitives, {time.time() - t0:.0f} s, {1000 * (time.time() - t0) / len(W):.1f} ms/primitive", params)
print("all: regret %.1f random %.1f top3 %.2f gain_pick %.1f gain_best %.1f gain_mean %.1f rank_corr %.2f" % tuple(np.nanmean(O[:, :7], 0)))
print("yaw: regret %.1f random %.1f top3 %.2f gain_pick %.1f gain_best %.1f gain_mean %.1f rank_corr %.2f" % tuple(np.nanmean(O[Y, :7], 0)), "n", int(Y.sum()))
print("tip: regret %.1f random %.1f top3 %.2f gain_pick %.1f gain_best %.1f gain_mean %.1f rank_corr %.2f" % tuple(np.nanmean(O[~Y, :7], 0)), "n", int((~Y).sum()))
print("corr |rot| %.2f, corr yaw %.2f; touched %.2f tipped %.2f blocked %.2f; predicted moved rate %.2f true %.2f" % (np.corrcoef(W[:, 0], W[:, 1])[0, 1], np.corrcoef(W[:, 2], W[:, 3])[0, 1], W[:, 4].mean(), W[:, 5].mean(), W[:, 6].mean(), (W[:, 0] > 0.05).mean(), (W[:, 1] > 0.05).mean()))
