"""Gate 5.2.1 primitive / route smoke on the Phase 5.2 layout (CLAUDE_INSTRUCTIONS_52 §12): for each pivot route, N valid attempts (pre-pivot
sources from the route's constructed families, or complete chains from the canonical start) and N intentionally difficult attempts (table:
low moment arm = lower-side contact and short arc; fixture: start far from the fixture and run the transport with a short length so contact is
not established; edge: tiny overhang / short transport). Every attempt is executed through Collector52 (logged in a labelled registry); the
summary lists entry validity, contact, pivot detection, face change, stability, loss, charged ticks, preparation chain completeness and the
loss-guard triggers. -> results/phase_5_2/registry/prims52.json
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v52/prims52.py --n 5"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play52 as P52
P51 = P52.P51; P5 = P52.P5; P311 = P52.P311; P38 = P52.P38


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=5); ap.add_argument("--out", default="results/phase_5_2/runs/prims"); a = ap.parse_args()
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text()); out = Path(a.out)
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=521, pool=30, k=1, decisions=10 ** 6, settle=14, scene_limit=10 ** 9, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P52.Collector52(ns, split, grasp, "Ours52", out, 521, 10 ** 9, P51.FAMS_LIB, dedup=False)
    C.scene_i = 0; C.sc = C.scene5(C.seed); C.sc["phys"] = C.phys5; C.sc["collision"] = "decomp"; P52.P51.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(C.sc["fixtures"])]
    C.env = P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); C.u = C.env.unwrapped; C.env.reset(seed=int(C.sc["seed"])); u = C.u; C.obj = u.obj; C.perm = P52.D.canon_perm(C.obj.hull)[0]
    C.bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in C.sc["fixtures"]]; C.edge_y = float(P311.EDGE_Y); rng = C.rng; C.roots = []; C.root_id = None; C.visits = {}; C.degree = {}; C.macro = {}; C.macro_fams = {}; C.fam_done = {}; C.val_log = []; C.dec_logs = []; C.nodes_seen = set(); C.node_new_entries = set(); C.last_children = []
    C.RG = P5.RootGen5(C.env, u, u.obj, C.entry, C.bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); C.RGc = P51.ORIG_ROOTGEN311(C.env, u, u.obj, C.entry, C.bx, C.T_GT, rng); C.index = dict(manifest=dict(prims=True), episodes=[], scenes=[], ticks=0, status="RUNNING"); geom = None; summary = {}
    def run_stage(e, m, fam, route, stage, mod=None):
        nonlocal geom
        if geom is None:
            geom = P311.PhysicalToolGeometry(ns.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
        for _ in range(10):
            us = C.one(fam, m, geom, C.obj, C.bx, rng)
            if us:
                break
        if not us:
            return None, None, "no_proposal"
        uu = dict(us[0], route=route, stage=stage)
        if mod:
            uu = mod(uu)
        key, vec = C.sig52(uu, e["node51"], e["d"]); saved = u.get_state_dict(); trec, ent = C.execute(e, m, geom, uu, key, vec, saved, f"prims_{route}")
        return trec, ent, None
    try:
        for route, chain, pre_fams, hard in (("table", ["tpivot"], ("partial", "balanced"), lambda uu: dict(uu, s=(np.asarray(uu["s"]) * np.array([1, 1, 0.3])).tolist(), Phi=float(np.radians(30)), ms=0.4)),
                                             ("fixture", ["seat", "hpivot"], ("seated",), lambda uu: dict(uu, L=0.02)), ("edge", ["to_edge", "eflip5"], ("edge_over",), lambda uu: dict(uu, L=0.02, overhang_frac=0.1))):
            rows = []
            for kind in ("valid_chain", "valid_prepivot", "hard"):
                for i in range(a.n):
                    if kind == "valid_prepivot":
                        e, m = C.new_root(pre_fams[i % len(pre_fams)])
                    else:
                        e, m = C.new_root("ordinary")
                    if e is None:
                        rows.append(dict(kind=kind, status="no_root")); continue
                    steps = []; fams = chain if kind != "valid_prepivot" else chain[-1:]
                    for si, fam in enumerate(fams):
                        stage = (si + 1) if kind != "valid_prepivot" else len(chain); trec, ent, why = run_stage(e, m, fam, route, stage, mod=(hard if (kind == "hard" and si == 0) else None))
                        if trec is None:
                            steps.append(dict(family=fam, status=why or "entry_fail")); break
                        steps.append(dict(family=fam, endpoint=trec["termination_reason"], ticks=trec["duration_ticks"], contact=trec.get("contact_established"), pivot=trec.get("pivot_detected"), face=trec.get("face_change"), stable=trec.get("stable_after_release"), lost=trec["object_lost"], impulse=trec.get("impulse_Ns"), rot=trec.get("rotation_deg"), moment=trec.get("moment_arm_m"), gap=trec.get("fixture_gap_src"), overhang=trec.get("overhang_src")))
                        if ent is None:
                            break
                        e, m = ent, u.measure()
                    rows.append(dict(kind=kind, steps=steps, complete=bool(steps and steps[-1].get("face") and steps[-1].get("stable")), lost=any(s.get("lost") for s in steps)))
            summary[route] = rows; print(route, [(r["kind"], [s.get("endpoint", s.get("status")) for s in r.get("steps", [])], r.get("complete"), r.get("lost")) for r in rows], flush=True)
        C.flush_shard(final=True)
    finally:
        C.env.close()
    Path("results/phase_5_2/registry/prims52.json").write_text(json.dumps(dict(n=a.n, routes=summary, charged=C.charged, exec311=P51.EXEC311_SHA, layout=P52.LAYOUT["sha"]), indent=1)); print("written")


if __name__ == "__main__":
    main()
