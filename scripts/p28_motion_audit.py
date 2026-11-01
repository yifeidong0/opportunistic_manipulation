"""Where do the ticks go? Runs the frozen planner on one cell and classifies every control tick by what was commanded and what the arm did.  python scripts/p28_motion_audit.py <asset> <tool> <out.json> [--goals ...] [--starts ...]"""
import argparse, collections, json
import numpy as np
import opportunistic_play.planning.eval28 as E
from opportunistic_play.envs.robot_controller import robot_force
from opportunistic_play.models.pom28 import POM
from opportunistic_play.models.wm28 import load_any
ap = argparse.ArgumentParser(); ap.add_argument("asset"); ap.add_argument("tool"); ap.add_argument("out"); ap.add_argument("--goals", nargs="+", default=["yaw180"]); ap.add_argument("--starts", type=int, nargs="+", default=[3, 4]); a = ap.parse_args()
L = []; prev = {}; base = E.force_reflex; envs = []; me = E.make_env


def fr(act, m):
    o = base(act, m); t = np.asarray(m["tcp_p"], float)
    L.append(dict(cmd=float(np.linalg.norm(np.asarray(act)[:3])), rot=float(np.linalg.norm(np.asarray(act)[3:6])), reflex=not np.allclose(o, act), F=float(robot_force(m)), dp=float(np.linalg.norm(t - prev["t"])) if "t" in prev else 0.0, z=float(t[2]), contact=any(c["pair"] == "robot" for c in m["contacts"]))); prev["t"] = t.copy(); return o


def mk(*x, **k):
    e = me(*x, **k); envs.append(e); return e


E.force_reflex = fr; E.make_env = mk
F = json.load(open("docs/cross_object_2_8/FROZEN.json"))
E.run_cell(a.asset, a.tool, a.out + ".d", policy="pom", starts=tuple(a.starts), goals=tuple(a.goals), planner=F["planner"], wm=load_any("results/oplay28/wm/s1"), pom=POM.load("results/oplay28/pom/p8"), verbose=False)
C = collections.Counter()
for x in L:
    k = "cmd0" if x["cmd"] < 0.02 and x["rot"] < 0.02 else "rot_only" if x["cmd"] < 0.02 else "cmd"
    k += "|moved" if x["dp"] >= 0.003 else "|still"; k += "|contact" if x["contact"] else "|free"; k += "|reflex" if x["reflex"] else ""; C[k] += 1
n = len(L); print(a.asset, a.tool, n, {k: round(v / n, 3) for k, v in C.most_common()}, "ik", envs[-1].unwrapped.ik_stats if envs else None, "mean cmd", round(np.mean([x["cmd"] for x in L]), 3), "mean dp", round(np.mean([x["dp"] for x in L]), 4), flush=True)
json.dump(dict(C=C, L=L), open(a.out, "w"))
