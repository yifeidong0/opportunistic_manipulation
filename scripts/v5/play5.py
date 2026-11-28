"""Phase 5 fixed-system play collector (PLAN_5 §3–5; subphases 5.01–5.06, 5.12–5.13): the Phase 4.1 matched-sibling collector
(scripts/v41/play41.py → play311 machinery: common finite table with edge, decomposed collision, exec311 executors, play38 archive / restore /
record schema) restricted to ONE fixed system from docs/cross_effector_wm_5/ASSETS_5.json:
  * fixed tool (screwdriver), rigid grasp (chosen_grasp), target asset and registered start rest pose (track B broad side / track H opening up),
    fixed physics (no domain randomisation: ASSETS_5 physics; mass = density x decomposition volume), one fixed 8 mm step at the registered
    offset from the nominal start; roots come from the fixed start family only (pose index fixed, planar jitter ±2 cm, yaw jitter ±10°);
  * primitive families restricted to the Phase 5 interaction set (planar push = slide / poke, planar yaw = yawarc, step seat, low-step pivot =
    hpivot, table pivot = tpivot) plus the bounded random interaction; matched siblings (arm M: base + perturbations + one independent draw);
  * records keep play38's schema so chunks41 / simrank41 / anal scripts read them unchanged; phys is written per scene as 'phase5_fixed'.
  P39_CTX=<run_id> P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \
    python scripts/v5/play5.py --track B --out results/phase_5/5.01/B/r0 --ticks 2000 --decisions 12 --k 8 --max-scenes 4 --seed 5001"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v41"); sys.path.insert(0, "scripts/v311"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38")
import play41 as P41
P311 = P41.P311; P38 = P41.P38; P39 = P311.P39
from opportunistic_play.envs.cube_scene import object_collision_mode

ASSETS = json.loads(Path("docs/cross_effector_wm_5/ASSETS_5.json").read_text()); PLAY5_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
FAMS5 = ("slide", "poke", "yawarc", "seat", "hpivot", "tpivot"); JITTER = dict(xy_m=0.02, yaw_deg=10.0); XY0 = (-0.05, -0.05)
P311.FAMS311 = FAMS5; P311.MIX311 = dict(ordinary=1.0)                                                 # Phase 5: fixed start family, Phase 5 interaction set


class RootGen5(P311.RootGen311):
    """Roots = the registered start rest pose with planar / yaw jitter (fixed start family); other root families are disabled."""

    def __init__(self, *a, pose_i=0, **k):
        super().__init__(*a, **k); self.pose_i = int(pose_i)

    def _ordinary(self, uniform_face=False):
        P = self.entry["poses"]; i = self.pose_i; yaw = float(self.rng.uniform(-JITTER["yaw_deg"], JITTER["yaw_deg"])); xy = [XY0[0] + float(self.rng.uniform(-JITTER["xy_m"], JITTER["xy_m"])), XY0[1] + float(self.rng.uniform(-JITTER["xy_m"], JITTER["xy_m"]))]
        Rs = R.from_euler("z", yaw, degrees=True) * R.from_quat(P[i]["q_xyzw"]); return i, np.array(xy, float), Rs


class Collector5(P41.Collector41):
    """Collector41 (matched siblings) on the fixed system; with --script the P-arm scripted sequences of play311 drive the base family of
    every decision (scripts: step_pivot = seat → hpivot → yawarc, table_pivot = tpivot → yawarc, push = slide → slide, yaw = yawarc → slide),
    and the K branches are matched siblings of that scripted family (play311's P arm drew K independent samples)."""

    def propose_branch(self, m, geom, obj, bx, rng, K, script_fam=None, node_key=None):
        if script_fam is None:
            return super().propose_branch(m, geom, obj, bx, rng, K, script_fam=None, node_key=node_key)
        from opportunistic_play.common import wxyz_to_R
        Rc = wxyz_to_R(m["q"]); self._g_body = Rc.inv().apply(np.array([0.0, 0.0, 1.0])); jl = lambda u: {k: (np.asarray(v, float).round(6).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in u.items()}
        base = None; u_env = getattr(self, "_u_env", None)
        for _ in range(12):
            us = self.one(script_fam, m, geom, obj, bx, rng)
            if not us:
                continue
            base = us[0]
            if u_env is None:
                break
            try:
                if P41.make_prim(dict(base), geom, obj, bx, u_env).prepare(m)[0]:
                    break
            except Exception:
                break
        if base is None:
            return []
        tag = base.get("tag", script_fam); out = [dict(base, tag=tag, sib=0, pert=dict(kind="base"), fam41=script_fam)]
        for k in range(1, K):
            if k == K - 1:
                us = self.one(script_fam, m, geom, obj, bx, rng)
                if us:
                    out.append(dict(us[0], tag=us[0].get("tag", script_fam), sib=k, pert=dict(kind="indep"), u_base=jl(base), fam41=script_fam)); continue
            v, pert = self.perturb(base, obj, rng); out.append(dict(v, tag=tag, sib=k, pert=pert, u_base=jl(base), fam41=script_fam))
        return out

    def __init__(self, a, split, grasp, track):
        super().__init__(a, split, grasp); self.track = track; sysd = ASSETS["systems"][track]; ph = ASSETS["physics"]; self.sysd = sysd
        self.spec = dict(self.spec, scale=1.0, name=f"{a.asset}@s1.0"); self.phys5 = dict(version="phase5_fixed", obj=dict(density=ph["density"], mu=ph["obj_mu"], scale=1.0, mass=sysd["mass_kg"], volume_m3=sysd["decomposition"]["volume_m3"], mass_rule="density x decomposition volume (geom310); fixed", name=self.spec["name"]), table_mu=ph["table_mu"], tool_mu=ph["tool_mu"], fixture_mu=ph["fixture_mu"], geom="geom310_v1")
        self.base.scene = self.scene5; P311.RootGen311 = lambda env, u, obj, entry, bx, T_GT, rng: RootGen5(env, u, obj, entry, bx, T_GT, rng, pose_i=sysd["start_pose_index"])

    def scene5(self, i):
        s = int(hashlib.sha256(f"{self.a.seed}:{self.a.asset}:{self.a.tool}:{i}:phase5".encode()).hexdigest(), 16) % (2 ** 31); st = ASSETS["step"]; q = self.sysd["start_pose"]["q_xyzw"]
        fx = [dict(center=[XY0[0], XY0[1] + st["offset_y"], st["half"][2]], half=list(st["half"]), yaw=float(st["yaw"]), mu=float(ASSETS["physics"]["fixture_mu"]))]
        return dict(seed=s, n=1, arrangement="phase5_step", holdout=False, fixtures=fx, pose=self.sysd["start_pose_index"], yaw_deg=0.0, xy=list(XY0), q_start_xyzw=list(q), rejected={}, constraint="low_step_8mm", recipe="phase5_fixed", height_m=st["height_m"], track=self.track)

    def run_scene(self, i):
        P39._cur["phys"] = self.phys5; sc, recs, trajs, stat = self._scene311(i); sc["phys"] = self.phys5; sc["collision"] = object_collision_mode(); sc["tool_collision"] = P311.S.CFG["scene"]["tool_collision"]; sc["edge_y"] = P311.EDGE_Y; return sc, recs, trajs, stat


def main():
    P29 = P38.P29; CAT = P38.CAT; S = P311.S; EDGE_Y = P311.EDGE_Y
    ap = argparse.ArgumentParser(); ap.add_argument("--track", required=True, choices=["B", "H"]); ap.add_argument("--out", required=True); ap.add_argument("--ticks", type=int, default=2000); ap.add_argument("--seed", type=int, default=5000); ap.add_argument("--k", type=int, default=8); ap.add_argument("--decisions", type=int, default=12); ap.add_argument("--scene-limit", type=float, default=900); ap.add_argument("--max-scenes", type=int, default=4); ap.add_argument("--families", default=None, help="comma list restricting the base families (default: all of FAMS5)"); ap.add_argument("--script", default=None, choices=[None, "step_pivot", "table_pivot", "push", "yaw"], help="scripted sequence (P arm) with matched siblings of the scripted family")
    ap.add_argument("--density", type=float, default=None, help="REGISTERED VARIANT: object density (kg/m3) instead of ASSETS_5 physics (mass = density x decomposition volume)"); ap.add_argument("--grasp", default=None, help="REGISTERED VARIANT: grasp id instead of ASSETS_5 chosen_grasp"); x = ap.parse_args()
    sysd = ASSETS["systems"][x.track]; x.tool = ASSETS["tool"]; x.grasp = x.grasp or ASSETS["chosen_grasp"]; x.asset = sysd["asset"]; x.fixture = "step"; x.arm = "P" if x.script else "M"
    if x.density is not None:
        ASSETS["physics"] = dict(ASSETS["physics"], density=float(x.density), variant=f"density {x.density:g}"); sysd["mass_kg"] = round(float(x.density) * sysd["decomposition"]["volume_m3"], 5)
    if x.families:
        P311.FAMS311 = tuple(f for f in x.families.split(",") if f)
    if x.script:
        P311.SCRIPTS = dict(step_pivot=["seat", "hpivot", "yawarc"], table_pivot=["tpivot", "yawarc"], push=["slide", "slide"], yaw=["yawarc", "slide"]); P311.SCRIPTS = {x.script: P311.SCRIPTS[x.script]}
    split = json.loads(P38.P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=30, k=x.k, decisions=x.decisions, settle=14, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm=x.arm, fixture="step", save_all=True)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector5(a, split, grasp, x.track)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="5M", arm=x.arm, script=x.script, families=list(P311.FAMS311), fixture="step", track=x.track, play5=PLAY5_SHA, play41=P41.PLAY41_SHA, play311=P311.PLAY311_SHA, exec311=P311.EXEC311_SHA, roots_sha=P311.ROOTS38_SHA, assets5=ASSETS.get("created"),
                                                                    scene=dict(edge_y=EDGE_Y, tool_collision=S.CFG["scene"]["tool_collision"], object_collision=object_collision_mode(), step=ASSETS["step"], physics=ASSETS["physics"], start_pose_index=sysd["start_pose_index"], jitter=JITTER, xy0=XY0), mixture=dict(p_rand=P311.P_RAND, families=list(P311.FAMS311), roots=dict(ordinary=1.0), reset=P41.RESET_M, pert=P41.PERT, k=x.k, script=(P311.SCRIPTS if x.script else None))), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, val_ticks=0, root_ticks=0, restores=0, status="RUNNING", stat_total={}, archive_bytes=0)
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time(); gf = out / "graph.json"; rf = out / "roots.json"
    if gf.exists():
        G = json.loads(gf.read_text()); C.visits = G.get("visits", {}); C.edges = G.get("edges", []); C.macro = G.get("macro", {}); C.macro_fams = {k: set(v) for k, v in G.get("macro_fams", {}).items()}; C.degree = {k: set(v) for k, v in G.get("degree", {}).items()}
    if rf.exists():
        C.roots = json.loads(rf.read_text())
    while I["ticks"] < x.ticks and i < x.max_scenes:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(out / fn, **arrs)
        P29.atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; arch = getattr(C, "_arch", []); ab = 0
        if arch:
            P29.atomic_savez(out / f"arch_{i:05d}.npz", **{f"{e['j']}/{k}": v for e in arch for k, v in P38.flat(e["state"])}); ab = (out / f"arch_{i:05d}.npz").stat().st_size
            P29.atomic_json(dict(context_sig=sc.get("context_sig"), entries=[{k: v for k, v in e.items() if k != "state"} for e in arch], validation=C.val_log, decisions=C.dec_logs), out / f"arch_{i:05d}.json")
        I["episodes"] += [dict(file=fn, key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=x.grasp, grasp_split="catalog", height_m=sc.get("height_m", 0.0)) for j, z in enumerate(trajs)]
        n_t = sum(int(r.get("charged", 0)) for r in recs) + int(stat["val_ticks"]); I["scenes"].append(dict({k: v for k, v in sc.items() if k != "root"}, root=sc.get("root"), n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=n_t)); I["ticks"] += n_t; I["val_ticks"] += int(stat["val_ticks"]); I["root_ticks"] += int(stat["root_ticks"]); I["restores"] += stat["restores"]; I["counts"] = C.counts; I["seconds"] += time.time() - t0; I["archive_bytes"] += ab
        for k_, v_ in stat.items():
            I["stat_total"][k_] = I["stat_total"].get(k_, 0) + v_
        P29.atomic_json(dict(visits=C.visits, edges=C.edges, macro=C.macro, macro_fams={k: sorted(v) for k, v in C.macro_fams.items()}, degree={k: sorted(v) for k, v in C.degree.items()}, n_nodes=len(C.visits), n_edges=len(C.edges)), gf); P29.atomic_json(C.roots, rf); P29.atomic_json(I, f); i += 1
        print(f"[play5 {x.track} {x.asset}] scene {i} valid={sc.get('start_valid')} dec {stat['decisions']} br {stat['branches']} face {stat['face_changes']} lost {stat['lost']} roots {stat['roots_ok']}/{stat['roots_tried']} restores {stat['restores']} inv {stat['invalid_restores']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    assert object_collision_mode() == "decomp", "Phase 5 play uses decomposed object collision"
    main()
