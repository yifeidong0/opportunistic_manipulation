"""Phase 3.11 matched play collection (CLAUDE_INSTRUCTIONS_311 §8.2). The Phase 3.10 corrected-geometry collector (scripts/v310/play310.py ->
play39 domain randomisation -> play38 two-graph archive, restore validation, record schema) in the Phase 3.11 common scene (finite table with a
reachable edge, decomposed object and tool collision) with the v311 executors (exec311.run_prim_full: Phase 3.8 families + yaw arc v1b +
transport to the edge + edge flip v5.1 + bounded random interaction; the repertoire of the G1 confirmation, GATES A3). Four collectors share the geometry, root generator and mixture, executor, parameter ranges, decisions per scene,
K branches per decision and the CHARGED simulator-tick budget per context (every simulated tick: branches incl. aborted ones, root
validation, restore validation):
  U   uniform play: branch families uniform over the feasible common library (80 % primitive / 20 % random interaction); resets: new root 0.2,
      uniform over the archive 0.8.
  P   primitive-guided play: scripted, parameter-varied sequences (reposition, yaw, single tip, two tips, step pivot, edge route = transport ->
      edge flip v5 -> yaw arc; no goals);
      the K branches of a decision all follow the script's current family (+ the common 20 % random interaction); the script continues from a
      random successful child; a new root starts each script (same decisions per scene).
  G1  state-graph play: uniform common library; resets: new root 0.1 / uniform archive 0.2 / coverage 0.7 (inverse visits of the fine state
      cell + inverse out-degree), no macro-transition priority.
  G2  dual-graph play: G1 + prioritisation of under-covered primitive/contact transitions: reset score adds the macro deficit of the entry's
      (cell, contact) node (families never executed from it) and a continuation bonus for states reached by a face change (second-tip
      opportunities) or left in contact (handoff/transient); branch families weighted 0.5 uniform + 0.5 by that deficit. Resets are global
      over the archive, never local best-child.
Roots: RootGen38 families (ordinary, near, face, near_step, seated, partial, partial_sup, balanced) plus edge-proximal roots 'edge_near'
(validated, settled; lowest-y vertex 0.5-3 cm inside the edge) and 'edge_over' (1-2.5 cm overhang with the COM >= 3 cm inside; settled).
  P39_SCALE=1.0 P39_CTX=<ctx> OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src \
    python scripts/v311/play311.py --arm G2 --tool ycb:048_hammer --grasp 048_hammer:g0 --asset 008_pudding_box --fixture none --ticks 6000 --seed 311 --out results/phase_3_11/play/G2/<ctx>"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38")
from opportunistic_play.phase311 import scene311 as S
S.install()
import play310 as P310
P39 = P310.P39; P38 = P39.P38
from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.envs.cube_scene import object_collision_mode
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
from opportunistic_play.phase310.edge310 import EDGE_Y
from opportunistic_play.phase310.geom310 import attach_mass310
from opportunistic_play.phase38.prims38 import propose
from opportunistic_play.phase38.roots38 import MIX_DIVERSE, ROOTS38_SHA, RootGen38
from opportunistic_play.phase39.dr39 import draw_phys
from scipy.spatial.transform import Rotation as R

PI = PAIR_IDX; PLAY311_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
FAMS311 = ("tpivot", "hpivot", "seat", "poke", "slide", "recontact", "yawarc", "to_edge", "eflip5")
P_RAND = 0.2
MIX311 = dict({k: 0.8 * v for k, v in MIX_DIVERSE.items()}, edge_near=0.12, edge_over=0.08)
SCRIPTS = dict(reposition=["slide", "slide"], yaw=["yawarc", "slide"], tip=["tpivot", "yawarc"], two_tips=["tpivot", "tpivot", "yawarc"], step_pivot=["seat", "hpivot", "yawarc"], edge_flip=["to_edge", "eflip5", "yawarc"])
RESET = dict(U=dict(root=0.2, rand=0.8), G1=dict(root=0.1, rand=0.2, cov=0.7), G2=dict(root=0.1, rand=0.2, dual=0.7))

# ---- common scene: decomposed tool collision for every env the play38 machinery builds (on top of play39's domain randomisation wrapper)
_mk = P38.make_rigid_env


def make_env311(tool, T_GT, grasp_width=0.02, tool_collision="hull", **kw):
    return _mk(tool, T_GT, grasp_width=grasp_width, tool_collision=S.CFG["scene"]["tool_collision"], coacd_threshold=S.CFG["scene"]["tool_coacd_threshold"], **kw)


P38.make_rigid_env = make_env311


from opportunistic_play.phase311.exec311 import EXEC311_SHA, run_prim_full


def run_primitive311(env, u, geom, obj, bx, uu, saved, cfg=None, reflex=True, log=True):
    rec, tr, end = run_prim_full(env, u, geom, obj, bx, uu, saved, log=log); rec["play311"] = PLAY311_SHA; return rec, tr, end


P38.run_primitive = run_primitive311


class RootGen311(RootGen38):
    def sample(self, family, tool_id):
        if family not in ("edge_near", "edge_over"):
            return super().sample(family, tool_id)
        from opportunistic_play.common import R_to_wxyz
        self.tool_id = tool_id; rng = self.rng; rec = dict(family=family, provenance="synthetically_initialized", roots_version=ROOTS38_SHA + "/edge311", accepted=False, why=None, val_ticks=0, tool_placed=False, u=None)
        i, xy, Rs = self._ordinary(uniform_face=True); rec["pose_i"] = int(i); V = Rs.apply(self.V); comb = Rs.apply(np.asarray(self.obj.hull.center_mass, float))
        if family == "edge_near":
            ymin = float(V[:, 1].min()); xy = np.array([xy[0], EDGE_Y + float(rng.uniform(0.005, 0.03)) - ymin])
        else:
            oh = float(rng.uniform(0.01, 0.025)); ymin = float(V[:, 1].min()); y = EDGE_Y - oh - ymin
            if (y + comb[1]) - EDGE_Y < 0.03:
                rec["why"] = "overhang_unsafe"; return rec, None
            xy = np.array([xy[0], y]); rec["overhang_req"] = oh
        self._apply_object(xy, Rs); ok, why, n, val = self._validate(need_settle=True); rec.update(accepted=bool(ok), why=why, val_ticks=int(n), val=val)
        if not ok:
            return rec, None
        m = self.u.measure(); agg = aggregate_pairs(m)
        rec.update(p=np.asarray(m["p"], float).round(5).tolist(), q=np.asarray(m["q"], float).round(5).tolist(), v=float(np.linalg.norm(m["v"])), w=float(np.linalg.norm(m["w"])), tcp_p=np.asarray(m["tcp_p"], float).round(4).tolist(), contacts=[bool(x) for x in agg["active"]], gap=None, settled=bool(np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15))
        return rec, self.u.get_state_dict()


class Collector311(P310.Collector310):
    def run_scene(self, i):
        ph = draw_phys(f"{P39.CTX}:{i}", scale=False); ph["obj"]["scale"] = P39.SCALE; ph = attach_mass310(ph, self.a.asset); P39._cur["phys"] = ph
        sc, recs, trajs, stat = self._scene311(i); sc["phys"] = ph; sc["collision"] = object_collision_mode(); sc["tool_collision"] = S.CFG["scene"]["tool_collision"]; sc["edge_y"] = EDGE_Y; return sc, recs, trajs, stat

    # ---------------------------------------------------------------- branch proposals: the common v311 library
    def fam_weights(self, m, obj, bx, node_key=None):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); sd, gap = P38.step_dir(obj, Rc, p, bx); w = {f: 1.0 for f in FAMS311}
        if not bx or gap > 0.008:
            w["hpivot"] = 0.0
        if not bx or gap > 0.2 or gap <= 0.004:
            w["seat"] = 0.0
        if not self._in_c:
            w["recontact"] = 0.0
        if self.a.arm == "G2" and node_key is not None:
            done = self.macro_fams.get(node_key, set()); fe = [f for f in w if w[f] > 0]; n_ = max(1, len(fe))
            for f in fe:
                w[f] = 0.5 / n_ + 0.5 * (float(f not in done) / max(1, sum(x not in done for x in fe)) if any(x not in done for x in fe) else 1.0 / n_)
        return w

    def one(self, fam, m, geom, obj, bx, rng):
        if fam == "rand":
            from opportunistic_play.phase311.rand311 import propose_rand
            us = propose_rand(m, geom, obj, bx, rng, n=1)
        elif fam == "yawarc":
            from opportunistic_play.phase311.yaw311 import propose_yawarc
            us = propose_yawarc(m, geom, obj, bx, rng, signs=(float(rng.choice([-1.0, 1.0])),), per_sign=1)
        elif fam == "eflip5":
            from opportunistic_play.phase311.edge311 import propose_eflip5
            us = propose_eflip5(m, geom, obj, bx, rng); rng.shuffle(us); us = [dict(x, Phi=float(np.radians(rng.uniform(85, 115))), overhang_frac=float(rng.uniform(0.25, 0.45)), y_frac=float(rng.uniform(0.4, 0.7))) for x in us[:1]]
        elif fam == "to_edge":
            from opportunistic_play.phase311.prims311b import gap_to_edge
            gap, _ = gap_to_edge(m, obj)
            us = [dict(x, tag="to_edge", L=float(np.clip(gap - rng.uniform(0.01, 0.03), 0.03, 0.15))) for x in propose("slide", m, geom, obj, bx, rng, n=1, d_w=np.array([0.0, -1.0, 0.0]))] if gap > 0.02 else []
        else:
            us = propose(fam, m, geom, obj, bx, rng, n=1)
        return [dict(x, tag=x.get("tag", fam)) for x in us]

    def propose_branch(self, m, geom, obj, bx, rng, K, script_fam=None, node_key=None):
        out = []; tries = 0; w = self.fam_weights(m, obj, bx, node_key); fams = [f for f in w if w[f] > 0]; pr = np.array([w[f] for f in fams]); pr /= pr.sum()
        while len(out) < K and tries < 6 * K:
            tries += 1
            if rng.random() < P_RAND:
                fam = "rand"
            elif script_fam is not None:
                fam = script_fam
            else:
                fam = str(rng.choice(fams, p=pr))
            us = self.one(fam, m, geom, obj, bx, rng)
            if us:
                out.append(us[0])
        return out

    # ---------------------------------------------------------------- reset choice
    def pick311(self, arch, rng, arm):
        ok = [e for e in arch if e["invalid"] < 2 and e["n_reset"] < 6]
        mix = RESET[arm]; r = rng.random(); acc = 0.0; b = "rand"
        for k, v in mix.items():
            acc += v
            if r < acc:
                b = k; break
        if b == "root" or not ok:
            return None, "root"
        if b == "rand":
            return ok[int(rng.integers(len(ok)))], "rand"
        S_ = []
        for e in ok:
            s = 1.0 / np.sqrt(1.0 + self.visits.get(e["key"], 0)) + 0.5 / np.sqrt(1.0 + len(self.degree.get(e["key"], set())))
            if b == "dual":
                mk = e["node"]["cell"] + "|" + str(int(e["node"]["touching"])); done = self.macro_fams.get(mk, set())
                s += 0.6 * (1.0 - len(done) / len(FAMS311)) + 0.5 * float(e.get("after_face_change", False)) + 0.3 * float(e["kind"] in ("handoff", "transient"))
            S_.append(s)
        S_ = np.array(S_); w = np.exp((S_ - S_.max()) / 0.3); w /= w.sum(); return ok[int(rng.choice(len(ok), p=w))], b

    # ---------------------------------------------------------------- scene (play38 Collector38.run_scene adapted to the four arms)
    def _scene311(self, i):
        a = self.a; sc = self.base.scene(i); rng = np.random.default_rng(sc["seed"] + 311); fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])] or None
        env = P38.make_rigid_env(a.tool, self.T_GT, grasp_width=self.grasp["width"], tool_collision="coacd", object_spec=self.spec, fixtures=fx); u = env.unwrapped; out_r, out_t = [], []
        stat = dict(decisions=0, branches=0, entry_fail=0, face_changes=0, handoffs=0, lost=0, val_ticks=0, root_ticks=0, roots_tried=0, roots_ok=0, restores=0, invalid_restores=0, archive=0, scripts=0); t0 = time.time()
        arch = []; self.degree = getattr(self, "degree", {}); self.macro_fams = getattr(self, "macro_fams", {}); self.val_log = []; self.fam_done = {}; self._arch = arch; self._in_c = False; self.dec_logs = []
        sc["context_sig"] = hashlib.sha256(json.dumps(dict(tool=a.tool, grasp=self.grasp["id"], asset=a.asset, fixtures=sc["fixtures"], play311=PLAY311_SHA, exec311=EXEC311_SHA, roots=ROOTS38_SHA), sort_keys=True).encode()).hexdigest()[:16]
        bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        try:
            RG = RootGen311(env, u, u.obj, self.entry, bx, self.T_GT, rng); geom = None; obj = None
            def new_root():
                for _ in range(8):
                    fam = str(rng.choice(list(MIX311), p=np.array(list(MIX311.values())) / sum(MIX311.values()))); stat["roots_tried"] += 1
                    rec, snap = RG.sample(fam, a.tool); rec.update(scene=i, j=len(self.roots)); self.roots.append(rec); stat["root_ticks"] += rec["val_ticks"]; stat["val_ticks"] += rec["val_ticks"]
                    if snap is not None:
                        stat["roots_ok"] += 1; return rec
                return None
            def root_entry(rr, d):
                m_ = u.measure(); agg_ = aggregate_pairs(m_); self._in_c = bool(agg_["active"][PI["robot"]]); e_ = self.add_entry(arch, "root", u, self.node(u, m_, bool(rr["settled"]), bx, self._in_c, False), m_, i, d, None, None, rr["j"]); e_["root_rec"] = rr["j"]; return e_
            r0 = new_root()
            if r0 is None:
                sc["start_valid"] = False; return sc, out_r, out_t, stat
            m = u.measure(); obj = u.obj; geom = PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); root_e = root_entry(r0, -1); cur = root_e; sc["start_valid"] = True; sc["root"] = {k: v for k, v in r0.items() if k != "u"}
            script = None; s_k = 0
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                script_fam = None
                if a.arm == "P":
                    if script is None or s_k >= len(SCRIPTS[script]) or cur is None:
                        script = str(rng.choice(sorted(SCRIPTS))); s_k = 0; stat["scripts"] += 1
                        if d > 0:
                            rr = new_root(); cur = root_entry(rr, d) if rr is not None else root_e
                    e, bucket = cur, "script:" + script; script_fam = SCRIPTS[script][s_k]; s_k += 1
                else:
                    e, bucket = self.pick311(arch, rng, a.arm)
                    if e is None:
                        rr = new_root(); e = root_entry(rr, d) if rr is not None else root_e
                    bucket = "b_" + bucket
                stat[bucket] = stat.get(bucket, 0) + 1; dec_log = dict(decision=d, bucket=bucket, entry=e["j"], kind=e["kind"], root=e.get("root"), restore=None, script_fam=script_fam)
                stat["restores"] += 1; ok, m = self.restore(u, e, stat); dec_log["restore"] = bool(ok)
                if not ok:
                    stat["invalid_restores"] += 1; e = root_e; stat["restores"] += 1; ok, m = self.restore(u, e, stat); dec_log.update(fallback_root=True, restore2=bool(ok), entry=e["j"])
                    if not ok:
                        break
                self.dec_logs.append(dec_log); saved = u.get_state_dict(); agg = aggregate_pairs(m); self._in_c = bool(agg["active"][PI["robot"]]); n_src = e["node"]; self.visits[n_src["key38"]] = self.visits.get(n_src["key38"], 0) + 1
                mk = n_src["cell"] + "|" + str(int(n_src["touching"])); cands = self.propose_branch(m, geom, obj, bx, rng, int(a.k), script_fam=(None if script_fam is None else script_fam), node_key=mk)
                if not cands:
                    cur = None; continue
                stat["decisions"] += 1; ends = []
                for uu in cands:
                    rec, tr, end = run_primitive311(env, u, geom, obj, bx, uu, saved)
                    if rec["endpoint"] == "entry_fail":
                        stat["entry_fail"] += 1; rec.update(scene=i, decision=d, root=e["root"], parent=e["j"], bucket=bucket, node_src=n_src["key38"], charged=0, arm=a.arm); out_r.append(rec); continue
                    stat["branches"] += 1; m2 = u.measure(); agg2 = aggregate_pairs(m2); settled2 = bool(rec["effect"].get("rest")) and rec["safety"] is None and not rec.get("handoff"); in_c2 = bool(agg2["active"][PI["robot"]])
                    n_dst = self.node(u, m2, settled2, bx, in_c2, rec.get("handoff", False)); fc = bool(n_src["cell"] != n_dst["cell"] and n_dst["settled"])
                    rec.update(scene=i, decision=d, root=e["root"], parent=e["j"], bucket=bucket, node_src=n_src["key38"], node_dst=n_dst["key38"], cell_src=n_src["cell"], cell_dst=n_dst["cell"], face_change=fc, group=f"{i}:{d}", arm=a.arm); stat["face_changes"] += int(fc); stat["handoffs"] += int(bool(rec.get("handoff"))); stat["lost"] += int(rec["endpoint"] in ("lost", "safety"))
                    ent = None
                    if end is not None:
                        ent = self.add_entry(arch, "handoff" if rec.get("handoff") else ("transient" if (in_c2 or not settled2) else "settled"), u, n_dst, m2, i, d, len(out_r), e["j"], e["root"]); ent["after_face_change"] = fc; stat["archive"] += 1; rec["arch"] = ent["j"]
                        self.degree.setdefault(n_src["key38"], set()).add(n_dst["key38"]); self.fam_done.setdefault(e["j"], []).append(dict(fam=uu["family"]))
                    fk = uu.get("tag") if uu.get("tag") in FAMS311 else uu["family"]; self.macro_fams.setdefault(mk, set()).add(fk); km = f"{mk}>{fk}"; self.macro.setdefault(km, {}); self.macro[km][n_dst["cell"] + "|" + rec["endpoint"]] = self.macro[km].get(n_dst["cell"] + "|" + rec["endpoint"], 0) + 1
                    self.edges.append(dict(src=n_src["key38"], dst=n_dst["key38"], family=uu["family"], tag=uu.get("tag"), endpoint=rec["endpoint"], face_change=fc, scene=i, decision=d, ticks=rec["charged"], rec=len(out_r), arch=rec.get("arch"), bucket=bucket))
                    out_r.append(rec); ends.append((rec, ent, n_dst))
                    if tr is not None:
                        out_t.append({k: (v.astype(np.float32) if hasattr(v, "dtype") and v.dtype == np.float64 else v) for k, v in tr.items()}); rec["traj"] = len(out_t) - 1; self.counts[rec["endpoint"]] = self.counts.get(rec["endpoint"], 0) + 1
                ok_e = [x for x in ends if x[1] is not None]
                cur = ok_e[int(rng.integers(len(ok_e)))][1] if ok_e else None                          # P: the script continues from a random successful child
        finally:
            env.close()
        return sc, out_r, out_t, stat


P38.Collector38 = Collector311


def main():
    P29 = P38.P29; CAT = P38.CAT
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=["U", "P", "G1", "G2"]); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="none")
    ap.add_argument("--ticks", type=int, default=6000); ap.add_argument("--seed", type=int, default=311); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=6); ap.add_argument("--decisions", type=int, default=10); ap.add_argument("--scene-limit", type=float, default=900); ap.add_argument("--max-scenes", type=int, default=60); x = ap.parse_args()
    split = json.loads(P38.P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=30, k=x.k, decisions=x.decisions, settle=14, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm=x.arm, fixture=x.fixture, save_all=True)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector311(a, split, grasp)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="311", arm=x.arm, fixture=x.fixture, play311=PLAY311_SHA, exec311=EXEC311_SHA, roots_sha=ROOTS38_SHA,
                                                                    scene=dict(edge_y=EDGE_Y, tool_collision=S.CFG["scene"]["tool_collision"], object_collision=object_collision_mode()), mixture=dict(p_rand=P_RAND, families=list(FAMS311), roots=MIX311, reset=RESET.get(x.arm), scripts=SCRIPTS if x.arm == "P" else None)), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, val_ticks=0, root_ticks=0, restores=0, status="RUNNING", stat_total={}, archive_bytes=0)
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
        print(f"[play311 {x.arm} {x.tool} {x.asset} {x.fixture}] scene {i} valid={sc.get('start_valid')} dec {stat['decisions']} br {stat['branches']} face {stat['face_changes']} lost {stat['lost']} roots {stat['roots_ok']}/{stat['roots_tried']} restores {stat['restores']} inv {stat['invalid_restores']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    assert object_collision_mode() == "decomp", "Phase 3.11 play uses decomposed object collision"
    main()
