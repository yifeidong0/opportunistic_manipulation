"""Why does the arm stop in free space? Runs one cell with the frozen planner and logs every tick where motion is commanded and neither position nor orientation changes: joint margins, contact pairs, IK counters.  python scripts/p28_stuck_audit.py <asset> <tool> <out.json>"""
import argparse, collections, json
import numpy as np
from scipy.spatial.transform import Rotation as R
import opportunistic_play.planning.eval28 as E
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.models.pom28 import POM
from opportunistic_play.models.wm28 import load_any
ap = argparse.ArgumentParser(); ap.add_argument("asset"); ap.add_argument("tool"); ap.add_argument("out"); ap.add_argument("--starts", type=int, nargs="+", default=[3]); a = ap.parse_args()
L = []; prev = {}; base = E.force_reflex; envs = []; me = E.make_env


def fr(act, m):
    t = np.asarray(m["tcp_p"], float); Q = wxyz_to_R(m["tcp_q"]); A = np.asarray(act, float); u = envs[-1].unwrapped; ik = dict(u.ik_stats)
    if "t" in prev:
        dp = float(np.linalg.norm(t - prev["t"])); dr = float((Q * prev["Q"].inv()).magnitude()); pa = prev["a"]; cmd = float(np.linalg.norm(pa[:3])); rot = float(np.linalg.norm(pa[3:6]))
        if (cmd > 0.1 or rot > 0.1) and dp < 0.0015 and dr < 0.01:
            q = u.agent.robot.get_qpos()[0, :7].cpu().numpy(); lim = u.agent.robot.get_qlimits()[0, :7].cpu().numpy(); mar = np.minimum(q - lim[:, 0], lim[:, 1] - q)
            L.append(dict(cmd=cmd, rot=rot, z=float(t[2]), margin=float(mar.min()), jmin=int(mar.argmin()), pairs=sorted({c["pair"] for c in m["contacts"]}), ik_fail=ik["failed"] - prev["ik"]["failed"], ik_retry=ik["retries"] - prev["ik"]["retries"]))
    prev.update(t=t.copy(), Q=Q, a=A.copy(), ik=ik); return base(act, m)


def mk(*x, **k):
    e = me(*x, **k); envs.append(e); return e


E.force_reflex = fr; E.make_env = mk; F = json.load(open("docs/cross_object_2_8/FROZEN.json"))
E.run_cell(a.asset, a.tool, a.out + ".d", policy="pom", starts=tuple(a.starts), planner=F["planner"], wm=load_any("results/oplay28/wm/s1"), pom=POM.load("results/oplay28/pom/f1"), verbose=False)
C = collections.Counter((tuple(x["pairs"]), x["ik_fail"] > 0, x["margin"] < 0.05, x["jmin"] if x["margin"] < 0.05 else -1) for x in L); print(a.asset, a.tool, len(L), "stuck ticks", C.most_common(8), flush=True); json.dump(L, open(a.out, "w"))
