"""Phase 3.6 play collection: the Phase 3.5 rigid-attachment collector (scripts/v35/play35.py: K = 8 labelled branches per decision from a saved
simulator state, charged ticks = branch + settle ticks of every executed branch, restores counted separately) with LOW fixtures: the fixture
footprint comes from the Phase 3.2 play pools of the declared category, and its height above the table is drawn uniformly in [h_min, h_max] = [1.5, 10] mm
per scene (centre z = h/2, half z = h/2; category 'none' = no fixture). Arms:
  U  uniform label set, uniform continuation (control);
  G  uniform label set, G0c graph-guided continuation (0.8 best node value / 0.2 random; value = 1/sqrt(1+visits) + tip-ease + gap bonus - unsettled).
The tip35 teacher arm (GB) is not collected in Phase 3.6: its Phase 3.5 gate (complete support -> rotate -> release -> settled change sequences)
reached 46/777 = 6 % < 50 %, and low fixtures remove the pivot blocker it needed; teacher integration stays unresolved (REPORT_36 §7).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v36/play36.py --arm G --tool ycb:048_hammer --grasp 048_hammer:g0 --asset 008_pudding_box \
      --fixture step --ticks 12000 --seed 1 --out results/phase_3_6/play/G/<ctx>"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play35 as P35
import play31 as P31
import opportunistic_play.play.play29 as P29

CAT = P35.CAT; H_RANGE = (0.0015, 0.010)


class Collector36(P35.Collector35):
    def scene(self, i):
        sc = super().scene(i); sc["height_m"] = 0.0
        if sc["fixtures"]:
            rng = np.random.default_rng(int(sc["seed"]) + 36); h = float(rng.uniform(*H_RANGE)); b = sc["fixtures"][0]
            b["half"] = [float(b["half"][0]), float(b["half"][1]), h / 2]; b["center"] = [float(b["center"][0]), float(b["center"][1]), h / 2]; sc["height_m"] = h; sc["constraint"] = "low_" + str(sc["constraint"])
            assert abs(b["center"][2] - b["half"][2]) < 1e-9 and b["center"][2] + b["half"][2] <= H_RANGE[1] + 1e-9
        return sc


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=["U", "G"]); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="none")
    ap.add_argument("--ticks", type=int, default=12000); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", required=True); ap.add_argument("--pool", type=int, default=30); ap.add_argument("--k", type=int, default=8); ap.add_argument("--decisions", type=int, default=12)
    ap.add_argument("--settle", type=int, default=14); ap.add_argument("--scene-limit", type=float, default=600); ap.add_argument("--max-scenes", type=int, default=40); x = ap.parse_args()
    split = json.loads(P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=x.pool, k=x.k, decisions=x.decisions, settle=x.settle, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm=x.arm, fixture=x.fixture)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector36(a, split, grasp)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="36", arm=x.arm, fixture=x.fixture, height_range_m=list(H_RANGE)), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, acq_ticks=0, restores=0, status="RUNNING", stat_total={})
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time()
    gf = out / "graph.json"
    if gf.exists():
        G = json.loads(gf.read_text()); C.visits = G.get("visits", {}); C.edges = G.get("edges", [])
    while I["ticks"] < x.ticks and i < x.max_scenes:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(out / fn, **arrs)
        P29.atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        I["episodes"] += [dict(file=fn, key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=x.grasp, grasp_split="catalog", height_m=sc["height_m"]) for j, z in enumerate(trajs)]
        n_t = sum(int(r["effect"]["ticks"] + r["effect"]["settle_ticks"]) for r in recs); I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=n_t)); I["ticks"] += n_t; I["restores"] += stat["restores"]; I["counts"] = C.counts; I["seconds"] += time.time() - t0
        for k_, v_ in stat.items():
            I["stat_total"][k_] = I["stat_total"].get(k_, 0) + v_
        P29.atomic_json(dict(visits=C.visits, edges=C.edges, n_nodes=len(C.visits), n_edges=len(C.edges)), gf); P29.atomic_json(I, f); i += 1
        print(f"[play36 {x.arm} {x.tool} {x.asset} {x.fixture} h={sc['height_m'] * 1000:.1f}mm] scene {i} valid={sc.get('start_valid')} decisions {stat['decisions']} recs {len(recs)} face {stat['face_changes']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
