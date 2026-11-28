"""Phase 4.1 matched-counterfactual play (PLAN_41 §4), arm M: the Phase 3.11 collector (scripts/v311/play311.py, untouched: common finite-table
scene, decomposed collision, RootGen311 roots incl. edge-proximal, exec311 executors, play38 archive + restore validation, play38 record
schema) with two changes made here:
  branches  every decision executes K matched SIBLINGS of ONE base primitive drawn from the common library at the restored state. Sibling 0 is
            the unperturbed base, siblings 1..K-2 perturb the base in a structured way (contact point moved 3-10 mm over the object surface and
            snapped to it, approach direction +-12 deg, tool roll +-25 deg, preload +-3 mm, speed cap re-drawn, target rotation / push length
            +-15 %, fall / push direction yawed +-15 deg about gravity) and sibling K-1 is an independent library draw of the same family
            (wide control). 20 % of decisions execute K bounded random interactions instead (ordinary motion / no-contact negatives, as play311).
  resets    root 0.25 / uniform archive 0.25 / milestone 0.5; milestone = archive states left in contact (transient, handoff) or reached by a
            support-face change (second-tip and release boundaries), weight 1 vs 0.15 for the other entries.
Records carry `sib` (sibling index), `pert` (the perturbation) and `u_base` (base parameters) next to the play311 fields; the same-start group
key of chunks312 / chunks41 (ctx | scene | decision | parent) therefore groups the K siblings of a decision.
  P39_SCALE=1.0 P39_CTX=<ctx> OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \
    python scripts/v41/play41.py --tool ycb:031_spoon --grasp 031_spoon:g0 --asset 009_gelatin_box --fixture step --ticks 6000 --k 10 --seed 41000 --out results/phase_4_1/play/M/<ctx>_s0"""
import argparse, hashlib, json, shutil, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38")
import play311 as P311
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.envs.cube_scene import object_collision_mode

from opportunistic_play.phase311.exec311 import make_prim

P38 = P311.P38; PLAY41_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
RESET_M = dict(root=0.25, rand=0.25, mile=0.5); PERT = dict(s_mm=(3.0, 10.0), a_deg=12.0, psi_deg=25.0, delta_m=0.003, Phi_frac=0.15, L_frac=0.15, d_deg=15.0, ms=(0.4, 0.6, 0.9)); MIN_DISK_GB = 3.0
_run = P311.run_primitive311


def _unit(v):
    n = np.linalg.norm(v); return v / n if n > 1e-9 else v


def _rot(v, axis, ang):
    return R.from_rotvec(_unit(axis) * ang).apply(v)


def run_primitive41(env, u, geom, obj, bx, uu, saved, cfg=None, reflex=True, log=True):
    rec, tr, end = _run(env, u, geom, obj, bx, uu, saved, cfg=cfg, reflex=reflex, log=log); rec["play41"] = PLAY41_SHA
    for k in ("sib", "pert", "u_base", "fam41"):
        if k in uu:
            rec[k] = uu[k]
    return rec, tr, end


P311.run_primitive311 = run_primitive41; P38.run_primitive = run_primitive41


class Collector41(P311.Collector311):
    def perturb(self, u, obj, rng):
        v = dict(u); P = obj.surface_p; N = obj.surface_n; pert = dict(kind="pert")
        if "s" not in u:                                                                           # edge flip v5 (eflip5): no contact point; perturb its own parameters
            v["Phi"] = float(u["Phi"] * (1 + rng.uniform(-PERT["Phi_frac"], PERT["Phi_frac"]))); v["overhang_frac"] = float(np.clip(u.get("overhang_frac", 0.35) + rng.uniform(-0.08, 0.08), 0.2, 0.5)); v["y_frac"] = float(np.clip(u.get("y_frac", 0.55) + rng.uniform(-0.12, 0.12), 0.35, 0.75))
            v["seed"] = int(rng.integers(1 << 30)); pert.update(Phi_rel=float(v["Phi"] / u["Phi"] - 1), overhang_frac=v["overhang_frac"], y_frac=v["y_frac"]); return v, pert
        s = np.asarray(u["s"], float); i0 = int(np.argmin(np.linalg.norm(P - s, axis=1))); t = _unit(np.cross(N[i0], rng.normal(size=3))); dmm = float(rng.uniform(*PERT["s_mm"])); target = s + t * dmm / 1000.0
        i1 = int(np.argmin(np.linalg.norm(P - target, axis=1))); v["s"] = P[i1].copy(); pert["s_mm"] = dmm; pert["s_moved_mm"] = float(1000 * np.linalg.norm(P[i1] - s))
        a = _unit(np.asarray(u["a"], float)); v["a"] = _unit(_rot(a, rng.normal(size=3), np.radians(rng.uniform(-PERT["a_deg"], PERT["a_deg"])))); pert["a_deg"] = float(np.degrees(np.arccos(np.clip(v["a"] @ a, -1, 1))))
        v["psi"] = float(u["psi"] + np.radians(rng.uniform(-PERT["psi_deg"], PERT["psi_deg"]))); v["delta"] = float(np.clip(u["delta"] + rng.uniform(-PERT["delta_m"], PERT["delta_m"]), 0.002, 0.02)); v["ms"] = float(rng.choice(PERT["ms"]))
        if u.get("Phi", 0.0):
            v["Phi"] = float(u["Phi"] * (1 + rng.uniform(-PERT["Phi_frac"], PERT["Phi_frac"])))
        if u.get("L", 0.0):
            v["L"] = float(max(0.01, u["L"] * (1 + rng.uniform(-PERT["L_frac"], PERT["L_frac"]))))
        d = np.asarray(u.get("d", [0, 0, 0]), float)
        if np.linalg.norm(d) > 1e-6:
            v["d"] = _unit(_rot(d, self._g_body, np.radians(rng.uniform(-PERT["d_deg"], PERT["d_deg"])))); pert["d_deg"] = float(np.degrees(np.arccos(np.clip(v["d"] @ _unit(d), -1, 1))))
        pert.update(psi_deg=float(np.degrees(v["psi"] - u["psi"])), delta_mm=float(1000 * (v["delta"] - u["delta"])), ms=v["ms"], Phi_rel=float(v.get("Phi", 0) / u["Phi"] - 1) if u.get("Phi") else None, L_rel=float(v.get("L", 0) / u["L"] - 1) if u.get("L") else None)
        return v, pert

    def propose_branch(self, m, geom, obj, bx, rng, K, script_fam=None, node_key=None):
        if self.a.arm != "M":
            return super().propose_branch(m, geom, obj, bx, rng, K, script_fam=script_fam, node_key=node_key)
        Rc = wxyz_to_R(m["q"]); self._g_body = Rc.inv().apply(np.array([0.0, 0.0, 1.0])); jl = lambda u: {k: (np.asarray(v, float).round(6).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in u.items()}
        if rng.random() < P311.P_RAND:
            out = []
            for _ in range(2 * K):
                us = self.one("rand", m, geom, obj, bx, rng)
                if us:
                    out.append(dict(us[0], sib=len(out), pert=dict(kind="rand"), fam41="rand"))
                if len(out) >= K:
                    break
            return out
        w = self.fam_weights(m, obj, bx, None); fams = [f for f in w if w[f] > 0]
        if not fams:
            return []
        pr = np.array([w[f] for f in fams]); pr /= pr.sum(); base = None; u_env = getattr(self, "_u_env", None)
        for _ in range(12):                                                                        # base = first library draw whose entry check (tool pose at the restored state) passes
            fam = str(rng.choice(fams, p=pr)); us = self.one(fam, m, geom, obj, bx, rng)
            if not us:
                continue
            base = us[0]
            if u_env is None:
                break
            try:
                if make_prim(dict(base), geom, obj, bx, u_env).prepare(m)[0]:
                    break
            except Exception:
                break
        if base is None:
            return []
        tag = base.get("tag", fam); out = [dict(base, tag=tag, sib=0, pert=dict(kind="base"), fam41=fam)]
        for k in range(1, K):
            if k == K - 1:
                us = self.one(fam, m, geom, obj, bx, rng)
                if us:
                    out.append(dict(us[0], tag=us[0].get("tag", fam), sib=k, pert=dict(kind="indep"), u_base=jl(base), fam41=fam)); continue
            v, pert = self.perturb(base, obj, rng); out.append(dict(v, tag=tag, sib=k, pert=pert, u_base=jl(base), fam41=fam))
        return out

    def pick311(self, arch, rng, arm):
        if arm != "M":
            return super().pick311(arch, rng, arm)
        ok = [e for e in arch if e["invalid"] < 2 and e["n_reset"] < 6]; r = rng.random()
        if r < RESET_M["root"] or not ok:
            return None, "root"
        if r < RESET_M["root"] + RESET_M["rand"]:
            return ok[int(rng.integers(len(ok)))], "rand"
        w = np.array([1.0 if (e["kind"] in ("transient", "handoff") or e.get("after_face_change")) else 0.15 for e in ok]); w /= w.sum()
        return ok[int(rng.choice(len(ok), p=w))], "mile"


P38.Collector38 = Collector41
_mk311 = P38.make_rigid_env; _HOLD = {}


def make_env41(*a, **k):
    env = _mk311(*a, **k); _HOLD["u_env"] = env.unwrapped; return env


P38.make_rigid_env = make_env41
_pb = Collector41.propose_branch


def _propose_with_env(self, *a, **k):
    self._u_env = _HOLD.get("u_env"); return _pb(self, *a, **k)


Collector41.propose_branch = _propose_with_env


def main():
    """play311.main with arm M, K = 10 by default, Collector41, Phase 4.1 manifest fields and a free-disk guard (otherwise identical)."""
    P29 = P38.P29; CAT = P38.CAT; S = P311.S; EDGE_Y = P311.EDGE_Y
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="none")
    ap.add_argument("--ticks", type=int, default=6000); ap.add_argument("--seed", type=int, default=41000); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=10); ap.add_argument("--decisions", type=int, default=10); ap.add_argument("--scene-limit", type=float, default=900); ap.add_argument("--max-scenes", type=int, default=60); x = ap.parse_args(); x.arm = "M"
    split = json.loads(P38.P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=30, k=x.k, decisions=x.decisions, settle=14, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture=x.fixture, save_all=True)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector41(a, split, grasp)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="41M", arm="M", fixture=x.fixture, play311=P311.PLAY311_SHA, play41=PLAY41_SHA, exec311=P311.EXEC311_SHA, roots_sha=P311.ROOTS38_SHA,
                                                                    scene=dict(edge_y=EDGE_Y, tool_collision=S.CFG["scene"]["tool_collision"], object_collision=object_collision_mode()), mixture=dict(p_rand=P311.P_RAND, families=list(P311.FAMS311), roots=P311.MIX311, reset=RESET_M, pert=PERT, k=x.k)), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, val_ticks=0, root_ticks=0, restores=0, status="RUNNING", stat_total={}, archive_bytes=0)
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time(); gf = out / "graph.json"; rf = out / "roots.json"
    if gf.exists():
        G = json.loads(gf.read_text()); C.visits = G.get("visits", {}); C.edges = G.get("edges", []); C.macro = G.get("macro", {}); C.macro_fams = {k: set(v) for k, v in G.get("macro_fams", {}).items()}; C.degree = {k: set(v) for k, v in G.get("degree", {}).items()}
    if rf.exists():
        C.roots = json.loads(rf.read_text())
    while I["ticks"] < x.ticks and i < x.max_scenes:
        if shutil.disk_usage(out).free / 1e9 < MIN_DISK_GB:
            print(f"[play41] free disk below {MIN_DISK_GB} GB: stopping after {i} scenes (resumable)", flush=True); I["status"] = "DISK_STOP"; P29.atomic_json(I, f); return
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
        print(f"[play41 M {x.tool} {x.asset} {x.fixture}] scene {i} valid={sc.get('start_valid')} dec {stat['decisions']} br {stat['branches']} face {stat['face_changes']} lost {stat['lost']} roots {stat['roots_ok']}/{stat['roots_tried']} restores {stat['restores']} inv {stat['invalid_restores']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    assert object_collision_mode() == "decomp", "Phase 4.1 play uses decomposed object collision"
    main()
