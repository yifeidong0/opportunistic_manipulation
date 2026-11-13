"""Phase 3.8 play collection with the v38 closed-loop primitive library, diverse validated roots and two linked graphs. One context = one
tool-grasp-object-fixture category; a scene = one fixture layout (height uniform in [1.5, 10] mm) and one root episode of D decisions with
K labelled branches per decision from one snapshot. Arms (PLAN_38 §3.4; proposer, executor, K, physics and charged budget identical):
  A  ordinary roots, uniform continuation (control)            B  diverse roots, uniform continuation (OmniReset-style reset design)
  C  diverse roots, local best-child continuation (G0c value)  D  diverse roots, fine-graph global reset (GR36 rule cov .75 / rand .20 / root .05)
  E  diverse roots, coupled guidance: new root .25 / local .25 / global archive (inverse visits x macro-edge deficit) .25 / model-error .25
     (model-error bucket = transient/handoff archive states until an L2 model is given with --l2; realised mixture logged)
Charged ticks = every simulated tick: branch (navigation, acquisition, core, release, settle), root validation, restore validation. Resets add
no physical edge; every record carries its root id, parent archive entry and bucket. Output (per context dir): index.json (resumable per scene),
rec_<scene>.json, sc_<scene>.npz (Phase 3.1 shard keys + phase per tick), arch_<scene>.npz/.json (snapshots), roots.json, graph.json (G_dyn
visits/edges, G_prim macro edges).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v38/play38.py --arm E --tool ycb:048_hammer --grasp 048_hammer:g0 \
      --asset 008_pudding_box --fixture step --ticks 6000 --seed 38 --out results/phase_3_8/play/E/<ctx>"""
import argparse, hashlib, json, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play36 as P36
import play31 as P31
import opportunistic_play.play.play29 as P29
from play36gr import to_np, to_torch, flat
from opportunistic_play.common import geodesic_deg, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.envs.physical_tool import PhysicalToolGeometry
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.phase35.env35 import make_rigid_env
from opportunistic_play.phase38.exec38 import run_primitive
from opportunistic_play.phase38.prims38 import FAMILIES, PRIMS38_SHA, propose, step_dir
from opportunistic_play.phase38.roots38 import MIX_DIVERSE, MIX_FIXTURE, MIX_ORDINARY, ROOTS38_SHA, RootGen38

CAT = P36.CAT; PI = PAIR_IDX; ENV_VERSION = "rigid_v2_inertia_floor_1e-3/play38_v1"
FAM_W = dict(tpivot=0.25, hpivot=0.20, seat=0.15, poke=0.20, slide=0.15, recontact=0.05)
FAM_W_F = dict(tpivot=0.22, hpivot=0.30, seat=0.20, poke=0.16, slide=0.08, recontact=0.04)      # arm F near a fixture: leaning-pushing-pivoting toward the fixture (user amendment 2026-11-13)
BUCKETS_D = dict(cov=0.75, rand=0.20, root=0.05); BUCKETS_E = dict(root=0.25, local=0.25, glob=0.25, err=0.25)
TOL_P, TOL_DEG, TOL_V = 0.005, 3.0, 0.05


def cont_value(node, visits):
    return 1.0 / np.sqrt(1.0 + visits.get(node["key"], 0)) + 0.5 * min(node["tip_ease"] / 3.0, 1.0) + 0.3 * float(node["gap_bin"] in ("touch", "near")) - 0.5 * float(not node["settled"])


class Collector38:
    def __init__(self, a, split, grasp):
        self.a = a; self.split = split; self.grasp = grasp; self.T_GT = np.asarray(grasp["T_GT"], float); self.entry = split["objects"][a.asset]
        from opportunistic_play.planning.eval28 import object_spec
        self.spec = object_spec(split, a.asset); self.visits = {}; self.edges = []; self.macro = {}; self.perm = None; self.counts = {}; self.l2 = None; self.roots = []
        self.base = P36.Collector36(a, split, grasp)

    def node(self, u, m, settled, bx, in_c, handoff):
        if self.perm is None:
            self.perm, _ = canon_perm(u.obj.hull)
        n = node_of(u.obj, m, bx, self.perm, settled); n["touching"] = bool(in_c); n["handoff"] = bool(handoff); n["key38"] = f"{n['key']}|{int(in_c)}|{int(settled)}"; return n

    # ------------------------------------------------------------------ archive
    def add_entry(self, arch, kind, u, node, m, scene, decision, rec_id, parent, root_id):
        e = dict(j=len(arch), key=node["key38"], kind=kind, node=node, p=[float(x) for x in m["p"]], q=[float(x) for x in m["q"]], v=float(np.linalg.norm(m["v"])), scene=scene, decision=decision, rec=rec_id, parent=parent, root=root_id, n_reset=0, invalid=0, err=None, state=to_np(u.get_state_dict())); arch.append(e); return e

    def families_from(self, arch, e):
        return {x["fam"] for x in self.fam_done.get(e["j"], [])}

    def pick(self, arch, rng, arm, stat):
        ok = [e for e in arch if e["invalid"] < 2 and e["n_reset"] < 6]
        if not ok:
            return arch[0], "root"
        if arm == "D":
            r = rng.random(); b = "cov" if r < BUCKETS_D["cov"] else "rand" if r < BUCKETS_D["cov"] + BUCKETS_D["rand"] else "root"
        else:
            r = rng.random(); b = "glob" if r < 0.5 else "err"
        if b == "root":
            return [e for e in arch if e["kind"] == "root"][-1], b
        if b == "cov":
            nres = {}
            for e in arch:
                nres[e["key"]] = nres.get(e["key"], 0) + e["n_reset"]
            S = np.array([1.0 / np.sqrt(1.0 + nres[e["key"]]) + 0.5 / np.sqrt(1.0 + len(self.degree.get(e["key"], set()))) for e in ok]); w = np.exp((S - S.max()) / 0.3); w /= w.sum()
            return ok[int(rng.choice(len(ok), p=w))], b
        if b == "glob":                                                       # inverse visits x macro-edge deficit (families not yet executed from this node's cell)
            S = []
            for e in ok:
                done = self.macro_fams.get(e["node"]["cell"] + "|" + str(int(e["node"]["touching"])), set()); S.append(1.0 / np.sqrt(1.0 + self.visits.get(e["key"], 0)) + 0.6 * (1.0 - len(done) / len(FAMILIES)))
            S = np.array(S); w = np.exp((S - S.max()) / 0.3); w /= w.sum(); return ok[int(rng.choice(len(ok), p=w))], b
        if b == "err":
            if self.l2 is not None and any(e["err"] is not None for e in ok):
                E = np.array([e["err"] if e["err"] is not None else np.nanmean([x["err"] for x in ok if x["err"] is not None]) for e in ok]); w = E - E.min() + 0.05; w /= w.sum(); return ok[int(rng.choice(len(ok), p=w))], b
            T = [e for e in ok if e["kind"] in ("transient", "handoff")]
            return (T[int(rng.integers(len(T)))] if T else ok[int(rng.integers(len(ok)))]), "err"
        return ok[int(rng.integers(len(ok)))], "rand"

    # ------------------------------------------------------------------ model-error bucket: L2 prediction error of executed branches, stored on the parent entry
    def l2_error(self, m, uu, rec, obj, bx):
        if self.l2 is None:
            return None
        from opportunistic_play.planning.mpc38 import Planner38
        from opportunistic_play.common import wxyz_to_R
        from scipy.spatial.transform import Rotation as R
        X = Planner38._x_row(self._l2_self, dict(m, tokens=m.get("tokens", np.zeros((3, 17), np.float32))), uu)[None]; P = self.l2.predict(X, self._l2_oid, self._l2_tid); mu = P["mu"].mean(0)[0]
        Rc = wxyz_to_R(m["q"]); R2 = Rc * R.from_rotvec(mu[6:9]); e = float(np.degrees((R2.inv() * wxyz_to_R(rec["graph"]["q2"])).magnitude())); return e

    def restore(self, u, e, stat):
        u.set_state_dict(to_torch(e["state"], u.get_state_dict())); u.agent.controller.reset(); need_contact = e["kind"] in ("transient", "handoff"); n_tick = 0
        for _ in range(2 if need_contact else 1):
            u.step(torch.zeros(1, 7)); m = u.measure(); agg = aggregate_pairs(m); n_tick += 1; touching = bool(agg["active"][PI["robot"]])
            if touching or not need_contact:
                break
        stat["val_ticks"] += n_tick; dp = float(np.linalg.norm(np.asarray(m["p"], float) - np.asarray(e["p"]))); dq = float(geodesic_deg(wxyz_to_R(m["q"]), wxyz_to_R(np.asarray(e["q"])))); v = float(np.linalg.norm(m["v"]))
        ok = dp < TOL_P and dq < TOL_DEG and (v < TOL_V if e["kind"] in ("settled", "root") else True) and (touching if need_contact else True); e["n_reset"] += 1; e["invalid"] += int(not ok)
        self.val_log.append(dict(j=e["j"], kind=e["kind"], ok=bool(ok), dp=round(dp, 4), dq=round(dq, 2), v=round(v, 3), touching=touching, ticks=n_tick)); return ok, m

    # ------------------------------------------------------------------ branch proposals
    def propose_branch(self, m, geom, obj, bx, rng, K):
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); sd, gap = step_dir(obj, Rc, p, bx); agg_c = self._in_c
        fix_bias = self.a.arm == "F" and sd is not None and gap < 0.2; w = dict(FAM_W_F if fix_bias else FAM_W)
        if not bx or gap > 0.008:
            w["hpivot"] = 0.0
        if not bx or gap > 0.2 or gap <= 0.004:
            w["seat"] = 0.0
        if not agg_c:
            w["recontact"] = 0.0
        fams = list(w); pr = np.array([w[f] for f in fams]); pr /= pr.sum(); out = []; tries = 0
        while len(out) < K and tries < 6 * K:
            tries += 1; fam = str(rng.choice(fams, p=pr)); us = propose(fam, m, geom, obj, bx, rng, n=1, d_w=(sd if (fix_bias and rng.random() < 0.8) else None))
            if us:
                out.append(us[0])
        return out

    # ------------------------------------------------------------------ scene
    def run_scene(self, i):
        a = self.a; sc = self.base.scene(i); rng = np.random.default_rng(sc["seed"] + 380); fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])] or None
        env = make_rigid_env(a.tool, self.T_GT, grasp_width=self.grasp["width"], tool_collision=CAT["tools"][a.tool]["collision"], object_spec=self.spec, fixtures=fx); u = env.unwrapped; out_r, out_t = [], []
        stat = dict(decisions=0, branches=0, entry_fail=0, face_changes=0, handoffs=0, lost=0, val_ticks=0, root_ticks=0, roots_tried=0, roots_ok=0, restores=0, invalid_restores=0, b_root=0, b_local=0, b_glob=0, b_err=0, b_cov=0, b_rand=0, archive=0); t0 = time.time()
        arch = []; self.degree = {}; self.macro_fams = {}; self.val_log = []; self.fam_done = {}; self._arch = arch; self._in_c = False; self.dec_logs = []; sc["context_sig"] = hashlib.sha256(json.dumps(dict(tool=a.tool, grasp=self.grasp["id"], asset=a.asset, fixtures=sc["fixtures"], env=ENV_VERSION, prims=PRIMS38_SHA, roots=ROOTS38_SHA), sort_keys=True).encode()).hexdigest()[:16]
        bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; mix = MIX_ORDINARY if a.arm == "A" else (MIX_FIXTURE if (a.arm == "F" and bx) else MIX_DIVERSE)
        try:
            RG = RootGen38(env, u, u.obj, self.entry, bx, self.T_GT, rng); geom = None; obj = None
            def new_root(kind_mix):
                for _ in range(8):
                    fam = str(rng.choice(list(kind_mix), p=np.array(list(kind_mix.values())) / sum(kind_mix.values()))); stat["roots_tried"] += 1
                    rec, snap = RG.sample(fam, a.tool); rec.update(scene=i, j=len(self.roots)); self.roots.append(rec); stat["root_ticks"] += rec["val_ticks"]; stat["val_ticks"] += rec["val_ticks"]
                    if snap is not None:
                        stat["roots_ok"] += 1; return rec
                return None
            r0 = new_root(mix)
            if r0 is None:
                sc["start_valid"] = False; return sc, out_r, out_t, stat
            m = u.measure(); obj = u.obj; geom = PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); agg = aggregate_pairs(m); self._in_c = bool(agg["active"][PI["robot"]])
            if self.l2 is not None and getattr(self, "_l2_self", None) is None:
                from opportunistic_play.planning.mpc38 import Planner38
                self._l2_self = Planner38.__new__(Planner38); self._l2_self.bx = bx
                if obj.name not in self.feat.wm.obj_ids:
                    self.feat.wm.add_object(obj.name, obj)
                self.feat.wm.add_tool(a.tool); self.feat.wm._stack(); self._l2_oid = np.array([self.feat.wm.obj_ids[obj.name]]); self._l2_tid = np.array([self.feat.wm.tool_ids[a.tool]])
            n0 = self.node(u, m, bool(r0["settled"]), bx, self._in_c, False); root_e = self.add_entry(arch, "root", u, n0, m, i, -1, None, None, r0["j"]); root_e["root_rec"] = r0["j"]; cur = root_e; sc["start_valid"] = True; sc["root"] = {k: v for k, v in r0.items() if k != "u"}
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                # ---- choose the start state of this decision
                bucket = "local"
                if a.arm == "D":
                    e, bucket = self.pick(arch, rng, "D", stat); bucket = "b_" + bucket
                elif a.arm in ("E", "F"):
                    r = rng.random(); bucket = "root" if r < BUCKETS_E["root"] else "local" if r < 0.5 else "glob" if r < 0.75 else "err"
                    if bucket == "root":
                        rr = new_root(mix)
                        if rr is not None:
                            m = u.measure(); agg = aggregate_pairs(m); self._in_c = bool(agg["active"][PI["robot"]]); e = self.add_entry(arch, "root", u, self.node(u, m, bool(rr["settled"]), bx, self._in_c, False), m, i, d, None, None, rr["j"]); e["root_rec"] = rr["j"]
                        else:
                            e, bucket = cur, "local"
                    elif bucket == "local":
                        e = cur
                    else:
                        e, bucket = self.pick(arch, rng, "E", stat)
                    bucket = "b_" + bucket
                else:
                    e = cur; bucket = "b_local"
                stat[bucket] = stat.get(bucket, 0) + 1; dec_log = dict(decision=d, bucket=bucket, entry=e["j"], kind=e["kind"], root=e.get("root"), restore=None)
                if e is not cur or d > 0:
                    stat["restores"] += 1; ok, m = self.restore(u, e, stat); dec_log["restore"] = bool(ok)
                    if not ok:
                        stat["invalid_restores"] += 1; e = root_e; stat["restores"] += 1; ok, m = self.restore(u, e, stat); dec_log.update(fallback_root=True, restore2=bool(ok), entry=e["j"])
                        if not ok:
                            break
                else:
                    m = u.measure()
                self.dec_logs.append(dec_log)
                saved = u.get_state_dict(); agg = aggregate_pairs(m); self._in_c = bool(agg["active"][PI["robot"]]); n_src = e["node"]; self.visits[n_src["key38"]] = self.visits.get(n_src["key38"], 0) + 1
                cands = self.propose_branch(m, geom, obj, bx, rng, int(a.k))
                if not cands:
                    break
                stat["decisions"] += 1; ends = []
                for uu in cands:
                    rec, tr, end = run_primitive(env, u, geom, obj, bx, uu, saved)
                    if rec["endpoint"] == "entry_fail":
                        stat["entry_fail"] += 1; rec.update(scene=i, decision=d, root=e["root"], parent=e["j"], bucket=bucket, node_src=n_src["key38"], charged=0); out_r.append(rec); continue
                    stat["branches"] += 1; m2 = u.measure(); agg2 = aggregate_pairs(m2); settled2 = bool(rec["effect"]["rest"]) and rec["safety"] is None and not rec["handoff"]; in_c2 = bool(agg2["active"][PI["robot"]])
                    n_dst = self.node(u, m2, settled2, bx, in_c2, rec["handoff"]); fc = bool(n_src["cell"] != n_dst["cell"] and n_dst["settled"])
                    rec.update(scene=i, decision=d, root=e["root"], parent=e["j"], bucket=bucket, node_src=n_src["key38"], node_dst=n_dst["key38"], cell_src=n_src["cell"], cell_dst=n_dst["cell"], face_change=fc, group=f"{i}:{d}"); stat["face_changes"] += int(fc); stat["handoffs"] += int(rec["handoff"]); stat["lost"] += int(rec["endpoint"] in ("lost", "safety"))
                    ent = None
                    if end is not None:
                        ent = self.add_entry(arch, "handoff" if rec["handoff"] else ("transient" if (in_c2 or not settled2) else "settled"), u, n_dst, m2, i, d, len(out_r), e["j"], e["root"]); stat["archive"] += 1; rec["arch"] = ent["j"]
                        self.degree.setdefault(n_src["key38"], set()).add(n_dst["key38"]); self.fam_done.setdefault(e["j"], []).append(dict(fam=uu["family"]))
                    if self.l2 is not None:
                        try:
                            err = self.l2_error(m, uu, rec, obj, bx); rec["l2_err_deg"] = err; e["err"] = err if e.get("err") is None else 0.5 * (e["err"] + err)
                        except Exception as ex:
                            rec["l2_err_deg"] = None; stat["l2_err_fail"] = stat.get("l2_err_fail", 0) + 1
                    mk = n_src["cell"] + "|" + str(int(n_src["touching"])); self.macro_fams.setdefault(mk, set()).add(uu["family"]); km = f"{mk}>{uu['family']}"; self.macro.setdefault(km, {}); self.macro[km][n_dst["cell"] + "|" + rec["endpoint"]] = self.macro[km].get(n_dst["cell"] + "|" + rec["endpoint"], 0) + 1
                    self.edges.append(dict(src=n_src["key38"], dst=n_dst["key38"], family=uu["family"], endpoint=rec["endpoint"], face_change=fc, scene=i, decision=d, ticks=rec["charged"], rec=len(out_r), arch=rec.get("arch")))
                    out_r.append(rec); ends.append((rec, ent, n_dst))
                    if tr is not None and (a.save_all or rec["effect"]["contact"] > 0 or rng.random() < 0.2):
                        out_t.append({k: (v.astype(np.float32) if hasattr(v, "dtype") and v.dtype == np.float64 else v) for k, v in tr.items()}); rec["traj"] = len(out_t) - 1
                        self.counts[rec["endpoint"]] = self.counts.get(rec["endpoint"], 0) + 1
                ok_e = [x for x in ends if x[1] is not None]
                if not ok_e:
                    cur = root_e; continue
                if a.arm in ("C", "E", "F") and rng.random() > 0.2:
                    cur = max(ok_e, key=lambda x: cont_value(x[2], self.visits) + 0.4 * float(x[0]["handoff"]) + 1e-3 * rng.random())[1]
                else:
                    cur = ok_e[int(rng.integers(len(ok_e)))][1]
        finally:
            env.close()
        return sc, out_r, out_t, stat


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=list("ABCDEF")); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="none")
    ap.add_argument("--ticks", type=int, default=6000); ap.add_argument("--seed", type=int, default=38); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=6); ap.add_argument("--decisions", type=int, default=10); ap.add_argument("--scene-limit", type=float, default=900); ap.add_argument("--max-scenes", type=int, default=60); ap.add_argument("--l2", default=None); ap.add_argument("--no-save-all", action="store_true", help="store only contact branches (+20 %) as before 23:05 on 2026-11-12; default stores every executed branch so the chronological play can be replayed"); x = ap.parse_args()
    split = json.loads(P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=30, k=x.k, decisions=x.decisions, settle=14, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm=x.arm, fixture=x.fixture, save_all=not x.no_save_all)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector38(a, split, grasp)
    if x.l2:
        from opportunistic_play.phase38.macro38 import FeatWM, Macro38
        C.feat = FeatWM("results/phase_3_6/models/w36_G", "cpu"); C.l2 = Macro38.load(Path("results/phase_3_8/models") / f"l2_{x.l2}", C.feat, "cpu")
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="38", arm=x.arm, fixture=x.fixture, l2=x.l2, prims_sha=PRIMS38_SHA, roots_sha=ROOTS38_SHA, env=ENV_VERSION), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, val_ticks=0, root_ticks=0, restores=0, status="RUNNING", stat_total={}, archive_bytes=0)
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time(); gf = out / "graph.json"; rf = out / "roots.json"
    if gf.exists():
        G = json.loads(gf.read_text()); C.visits = G.get("visits", {}); C.edges = G.get("edges", []); C.macro = G.get("macro", {})
    if rf.exists():
        C.roots = json.loads(rf.read_text())
    while I["ticks"] < x.ticks and i < x.max_scenes:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(out / fn, **arrs)
        P29.atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]; arch = getattr(C, "_arch", []); ab = 0
        if arch:
            P29.atomic_savez(out / f"arch_{i:05d}.npz", **{f"{e['j']}/{k}": v for e in arch for k, v in flat(e["state"])}); ab = (out / f"arch_{i:05d}.npz").stat().st_size
            P29.atomic_json(dict(context_sig=sc.get("context_sig"), entries=[{k: v for k, v in e.items() if k != "state"} for e in arch], validation=C.val_log, decisions=C.dec_logs), out / f"arch_{i:05d}.json")
        I["episodes"] += [dict(file=fn, key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=x.grasp, grasp_split="catalog", height_m=sc.get("height_m", 0.0)) for j, z in enumerate(trajs)]
        n_t = sum(int(r.get("charged", 0)) for r in recs) + int(stat["val_ticks"]); I["scenes"].append(dict({k: v for k, v in sc.items() if k != "root"}, root=sc.get("root"), n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=n_t)); I["ticks"] += n_t; I["val_ticks"] += int(stat["val_ticks"]); I["root_ticks"] += int(stat["root_ticks"]); I["restores"] += stat["restores"]; I["counts"] = C.counts; I["seconds"] += time.time() - t0; I["archive_bytes"] += ab
        for k_, v_ in stat.items():
            I["stat_total"][k_] = I["stat_total"].get(k_, 0) + v_
        P29.atomic_json(dict(visits=C.visits, edges=C.edges, macro=C.macro, n_nodes=len(C.visits), n_edges=len(C.edges)), gf); P29.atomic_json(C.roots, rf); P29.atomic_json(I, f); i += 1
        print(f"[play38 {x.arm} {x.tool} {x.asset} {x.fixture} h={sc.get('height_m', 0) * 1000:.1f}mm] scene {i} valid={sc.get('start_valid')} dec {stat['decisions']} br {stat['branches']} face {stat['face_changes']} hand {stat['handoffs']} roots {stat['roots_ok']}/{stat['roots_tried']} restores {stat['restores']} inv {stat['invalid_restores']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
