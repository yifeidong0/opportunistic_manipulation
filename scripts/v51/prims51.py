"""Phase 5.1 primitive smoke validation (5.1.2): a few direct executions of every family from physically appropriate states on the fixed box
system, through the same executor and registry as the collectors (the run is labelled 'prims' and never enters a comparison). For each family:
source = canonical root (slide, poke, yawarc, tpivot, recontact after a contact-leaving primitive), near_step constructed root (seat, hpivot),
edge_near constructed root (to_edge, eflip5). Records entry failures, endpoints, charged ticks, object loss and whether the executor version
matches exec311. -> results/phase_5_1/runs/prims/<family>/ and results/phase_5_1/registry/prims51.json.
  P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v51/prims51.py --n 4"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np

sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "src")
import play51 as P
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs

SOURCE = dict(slide="ordinary", poke="ordinary", yawarc="ordinary", tpivot="ordinary", recontact="ordinary", seat="near_step", hpivot="seated", to_edge="edge_near", eflip5="edge_near", rand="ordinary")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=4); ap.add_argument("--out", default="results/phase_5_1/runs/prims"); a = ap.parse_args()
    sysd = P.P5.ASSETS["systems"]["B"]; grasp = P.P38.CAT["grasps"][P.P5.ASSETS["chosen_grasp"]]; split = json.loads(P.P38.P31.split_file().read_text()); out = Path(a.out); summary = {}
    ns = argparse.Namespace(asset=sysd["asset"], tool=P.P5.ASSETS["tool"], seed=512, pool=30, k=1, decisions=10 ** 6, settle=14, scene_limit=10 ** 9, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = P.Collector51(ns, split, grasp, "U51", out / "all", 512, 10 ** 9, P.FAMS_LIB, dedup=False); C.arm = "Ours51"; MIX_SAVE = dict(P.MIX["Ours51"]); P.MIX["Ours51"] = dict(fresh=1.0)
    # set up the environment exactly as run_all does, then drive the families manually
    import types
    C.scene_i = 0; C.sc = C.scene5(C.seed); P.P39._cur["phys"] = C.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(C.sc["fixtures"])]
    C.env = P.P38.make_rigid_env(ns.tool, C.T_GT, grasp_width=C.grasp["width"], tool_collision="coacd", object_spec=C.spec, fixtures=fx); C.u = C.env.unwrapped; C.env.reset(seed=int(C.sc["seed"])); u = C.u; C.obj = u.obj; C.perm = P.D.canon_perm(C.obj.hull)[0]
    C.bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in C.sc["fixtures"]]; C.edge_y = float(P.P311.EDGE_Y); rng = C.rng; C.roots = []; C.root_id = None; C.visits = {}; C.degree = {}; C.macro = {}; C.macro_fams = {}; C.fam_done = {}; C.val_log = []; C.dec_logs = []; C.nodes_seen = set(); C.node_new_entries = set(); C.last_children = []
    C.RG = P.P5.RootGen5(C.env, u, u.obj, C.entry, C.bx, C.T_GT, rng, pose_i=C.sysd["start_pose_index"]); C.RGc = P.ORIG_ROOTGEN311(C.env, u, u.obj, C.entry, C.bx, C.T_GT, rng); C.index = dict(manifest=dict(prims=True), episodes=[], scenes=[], ticks=0, status="RUNNING"); geom = None
    try:
        for fam in P.FAMS_LIB + ("rand",):
            rows = []; tries = 0
            while len(rows) < a.n and tries < 3 * a.n:
                tries += 1; e, m = C.new_root(SOURCE[fam])
                if e is None:
                    rows.append(dict(status="no_root", source=SOURCE[fam])); continue
                if geom is None:
                    geom = P.P311.PhysicalToolGeometry(ns.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
                if fam == "recontact":                                                              # needs a state in contact: execute a poke first, keep contact if the executor hands off
                    us = C.draw("seat", m, geom, rng) or C.draw("poke", m, geom, rng)
                    if us:
                        key, vec = P.D.action_signature(us[0], e["node51"], None, ""); trec, ent = C.execute(e, m, geom, us[0], key, vec, u.get_state_dict(), "prims_pre")
                        if ent is None or not ent["node"]["touching"]:
                            rows.append(dict(status="no_contact_state")); continue
                        e, m = ent, u.measure(); C._in_c = True
                us = C.draw(fam, m, geom, rng)
                if not us:
                    rows.append(dict(status="no_proposal", source=SOURCE[fam])); continue
                key, vec = P.D.action_signature(us[0], e["node51"], None, ""); saved = u.get_state_dict(); t0 = time.time(); trec, ent = C.execute(e, m, geom, us[0], key, vec, saved, "prims")
                if trec is None:
                    rows.append(dict(status="entry_fail", source=SOURCE[fam])); continue
                rows.append(dict(status="executed", source=SOURCE[fam], endpoint=trec["termination_reason"], ticks=trec["duration_ticks"], lost=trec["object_lost"], face_change=trec["face_change"], end_in_contact=trec["end_in_contact"], effect=dict(tilt=round(float(trec["effect"].get("tilt_settled", 0.0)), 1), ang=round(float(trec["effect"].get("ang_settled", 0.0)), 1), env=bool(trec["effect"].get("env"))), executor_version=trec["executor_version"], wall=round(time.time() - t0, 1)))
            summary[fam] = rows; print(fam, [r["status"] + ("/" + r["endpoint"] if r.get("endpoint") else "") for r in rows], flush=True)
        C.flush_shard(final=True)
    finally:
        C.env.close()
    P.MIX["Ours51"] = MIX_SAVE; reg = Path("results/phase_5_1/registry/prims51.json"); reg.write_text(json.dumps(dict(n_per_family=a.n, exec311=P.EXEC311_SHA, families=summary, charged=C.charged), indent=1)); print("written", reg)


if __name__ == "__main__":
    main()
