"""Phase 3.8 Gate A probe: repeatability of the closed-loop primitive families (prims38) on ordinary starts of one tool-grasp-object-fixture
context. For every sampled scene: tpivot variants from the start; seat variants, and from every seated handoff state hpivot variants; poke and
slide variants. Every attempt is recorded with its endpoint, events and the measured support-face change (graph213 node cell). Resumable per
scene (results/phase_3_8/probe/<ctx>/probe.json, atomic).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v38/probe38.py --tool ycb:048_hammer --grasp 048_hammer:g0 \
      --asset 008_pudding_box --fixture step --height 10 --scenes 6 --n 3 --seed 1 --out results/phase_3_8/probe/<ctx>"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play36 as P36
import play31 as P31
import opportunistic_play.play.play29 as P29
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import aggregate_pairs
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.phase38.exec38 import run_primitive
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, propose
from opportunistic_play.planning.eval28 import settle

CAT = P36.CAT


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="step"); ap.add_argument("--height", type=float, default=10.0)
    ap.add_argument("--scenes", type=int, default=6); ap.add_argument("--n", type=int, default=3); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", required=True); ap.add_argument("--families", default="tpivot,seat,hpivot,poke,slide"); ap.add_argument("--save-traj", action="store_true"); x = ap.parse_args()
    split = json.loads(P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]; fams = x.families.split(",")
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=30, k=8, decisions=12, settle=14, scene_limit=600, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="U", fixture=x.fixture)
    C = P36.Collector36(a, split, grasp); out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "probe.json"
    I = json.loads(f.read_text()) if f.exists() else dict(ctx=dict(tool=x.tool, grasp=x.grasp, asset=x.asset, fixture=x.fixture, height_mm=x.height, seed=x.seed, version=PRIMS38_SHA), scenes=[], attempts=[], status="RUNNING")
    T_GT = np.asarray(grasp["T_GT"], float); perm = None
    for i in range(len(I["scenes"]), x.scenes):
        sc = C.scene(i); t0 = time.time()
        if sc["fixtures"] and x.fixture != "none":
            h = x.height / 1000.0; b = sc["fixtures"][0]; b["half"][2] = h / 2; b["center"][2] = h / 2; sc["height_m"] = h
        fx = [dict(name=f"fx{k}", center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0), mu=b.get("mu", 0.6)) for k, b in enumerate(sc["fixtures"])] or None; q = sc["q_start_xyzw"]
        env = make_rigid_env(x.tool, T_GT, grasp_width=grasp["width"], tool_collision=CAT["tools"][x.tool]["collision"], object_spec=C.spec, fixtures=fx); u = env.unwrapped; rng = np.random.default_rng(sc["seed"] + 38); att = []
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31)))
            for _ in range(3):
                u.step(torch.zeros(1, 7))
            if any(c["role"] in ("cube", "table", "fixture") for c in u.tool_contacts()):
                I["scenes"].append(dict(i=i, valid=False, why="init_collision")); P29.atomic_json(I, f); continue
            ok, _ = settle(env, u); m = u.measure(); saved = u.get_state_dict(); geom = PhysicalToolGeometry(x.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); obj = u.obj; bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
            if perm is None:
                perm, _ = canon_perm(obj.hull)
            n0 = node_of(obj, m, bx, perm, True)
            def run(fam, saved_, src, n0_):
                res = []; n_exec = 0
                for uu in propose(fam, u.measure(), geom, obj, bx, rng, n=8 * x.n):
                    if n_exec >= x.n:
                        break
                    rec, tr, end = run_primitive(env, u, geom, obj, bx, uu, saved_); m2 = u.measure(); n1 = node_of(obj, m2, bx, perm, bool(rec.get("effect", {}).get("rest", False))); n_exec += int(rec["endpoint"] != "entry_fail")
                    rec.update(scene=i, src=src, node0=n0_["key"], node1=n1["key"], face_change=bool(n0_["cell"] != n1["cell"] and n1["settled"]), wall=round(time.time() - t0, 1)); att.append(rec); res.append((rec, end, n1))
                    print(f"  [{fam}] {rec['endpoint']}/{rec['reason']} ticks {rec['ticks']}+{rec['settle_ticks']} theta {rec.get('theta_max_deg', 0):.0f} crit {rec.get('th_crit_deg')} face {rec['face_change']} ev {rec['events'][-3:]}", flush=True)
                return res
            for fam in fams:
                if fam == "hpivot":
                    continue
                res = run(fam, saved, "start", n0)
                if fam == "seat" and "hpivot" in fams:
                    for rec, end, n1 in res:
                        if rec["endpoint"] == "handoff" and end is not None:
                            run("hpivot", end, f"seat:{len(att) - 1}", n1)
            if "hpivot" in fams and "seat" not in fams:
                run("hpivot", saved, "start", n0)
        finally:
            env.close()
        I["attempts"] += att; I["scenes"].append(dict(i=i, valid=True, height_m=sc.get("height_m", 0.0), n_attempts=len(att), wall=round(time.time() - t0, 1))); P29.atomic_json(I, f)
        print(f"[probe38 {x.tool} {x.asset} {x.fixture} {x.height}mm] scene {i} attempts {len(att)} wall {time.time() - t0:.0f}s", flush=True)
    I["status"] = "COMPLETE"; by = {}
    for r in I["attempts"]:
        k = r["family"]; by.setdefault(k, dict(n=0, entry_fail=0, released_settled=0, handoff=0, face_change=0, lost=0, stalled=0, aborted=0, timeout=0, safety=0, no_contact=0)); by[k]["n"] += 1; by[k][r["endpoint"]] = by[k].get(r["endpoint"], 0) + 1; by[k]["face_change"] += int(r.get("face_change", False))
    I["summary"] = by; P29.atomic_json(I, f); print(json.dumps(by, indent=1))


if __name__ == "__main__":
    main()
