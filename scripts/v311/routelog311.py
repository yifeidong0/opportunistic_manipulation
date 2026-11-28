"""Re-execute verified coverage routes (or arbitrary primitive sequences) closed-loop in a freshly built common scene WITH the tick log, and
keep the run only if its outcome matches the stored verification (same resting face; rotation error within 5 deg) -- so a rendered route is a
real, counted physical execution, not a staged one. Output results/phase_3_11/videos/routes/<set>/<pool>/<cell>.json with log (q, p, qpos,
tool_p, tool_q, tcp, J per pair, phase, segment index / family) for scripts/v311/vid311.py.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/routelog311.py --set SMOKE311B --pool new2_s2 --cells ... [--manifest ...]"""
import argparse, json, os, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311 as C
from opportunistic_play.bench210.eval210 import GoalSpec
from opportunistic_play.phase311 import scene311 as S
from opportunistic_play.phase311.exec311 import run_prim_full


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--set", default="SMOKE311B"); ap.add_argument("--pool", default="new2_s2"); ap.add_argument("--cells", nargs="+", required=True); ap.add_argument("--manifest", default=None); a = ap.parse_args()
    man = json.loads(Path(a.manifest or f"docs/cross_effector_wm_3_11/{a.set}_manifest.json").read_text()); cells = {c["id"]: c for p in man["pairs"] for c in p["cells"]}
    for cid in a.cells:
        rec = json.loads((Path("results/phase_3_11/coverage") / a.set / a.pool / f"{cid}.json").read_text()); ver = [v for v in rec.get("verify", []) if v["ok"]]
        cl = {x["nid"]: x for x in rec.get("claims", [])}; out = Path("results/phase_3_11/videos/routes") / a.set / a.pool / f"{cid}.json"
        if not ver or out.exists():
            print(cid, "skip", "no verified route" if not ver else "exists"); continue
        c = cells[cid]; sc = C.cell_scene(c, man); env, u, info = S.make(sc)
        try:
            m, g, obj, bx = S.bodies(sc, u); goal = GoalSpec(p=None, R=R.from_quat(c["q_goal_xyzw"]), tol_deg=float(c["tol_deg"]), tol_m=float(c["tol_m"])); J = C.Judge(obj, goal, c["q_goal_xyzw"])
            # the verified route's primitive sequence (claims store family:tag labels; the full parameters are in the search rows' u of the claimed node chain)
            rows = {x["nid"]: x for x in rec["rows"] if "nid" in x}; chain = []; nid = ver[0]["nid"]
            while nid in rows:
                chain.append(dict(rows[nid]["u"], family=rows[nid]["family"], tag=rows[nid]["tag"])); nid = rows[nid]["parent"]
            chain = chain[::-1]; L = dict(q=[], p=[], qpos=[], tool_p=[], tool_q=[], tcp=[], J=[], phase=[], seg=[], family=[]); j0 = J(m["q"], m["p"], m["v"], m["w"])
            for si, uu in enumerate(chain):
                r, tr, st = run_prim_full(env, u, g, obj, bx, uu, saved=None, log=True, max_ticks=800)
                if tr is None:
                    break
                n0 = 0 if si == 0 else 1
                for k in range(n0, len(tr["cube_q"])):
                    for key, src in (("q", "cube_q"), ("p", "cube_p"), ("qpos", "qpos"), ("tool_p", "tool_p"), ("tool_q", "tool_q"), ("tcp", "tcp_p"), ("J", "agg_J")):
                        L[key].append(np.asarray(tr[src][k], float).round(5).tolist())
                    L["phase"].append(str(tr["phase"][k])); L["seg"].append(si); L["family"].append(uu["family"] + ":" + str(uu.get("tag")))
                if st is None:
                    break
            mf = u.measure(); jf = J(mf["q"], mf["p"], mf["v"], mf["w"]); vj = ver[0]["j"]; match = bool(jf["face"] == vj["face"] and abs(jf["eR"] - vj["eR"]) <= 5.0)
            res = dict(cell=c, pool=a.pool, set=a.set, route=[x["family"] + ":" + str(x.get("tag")) for x in chain], start=j0, end=jf, verified=vj, match=match, scene=info, tool=sc["tool"], asset=c["asset"], grasp_id=c["grasp_id"], q_goal_xyzw=c["q_goal_xyzw"], boxes=c.get("boxes"), log=L)
            print(cid, "route", res["route"], "end", jf, "verified", vj, "match", match, flush=True)
            if match:
                out.parent.mkdir(parents=True, exist_ok=True); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, out)
        finally:
            env.close()


if __name__ == "__main__":
    main()
