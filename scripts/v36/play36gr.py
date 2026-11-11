"""Phase 3.6 §13 extension — arm GR: global graph-indexed diverse reset (new entry point; play36.py / play35.py are untouched).
Same contexts, seeds, scene construction (low fixture h ~ U(1.5, 10) mm), K = 8 uniform feasible branches, horizon and charging as arms U / G.
Difference: after every decision the collector does NOT continue from a child of the current node. It keeps, per compatible context
(= one scene: tool instance, grasp T_GT, target instance, fixture box, simulator version; signature hashed into every entry), a persistent
archive of every physically reached state (root after start settling, the HOLD state at the end of each executed primitive, the SETTLED state
after release), bounded to EX_PER_KEY exemplars per node key (deterministic: keep the first EX_PER_KEY seen), and resets to a node SAMPLED from the
whole archive:
  PRIMARY ARM (HOLD_BUCKET = False, frozen 22:35 after the smoke gate): resets go to validated SETTLED / root snapshots only (cov 0.75 / rand 0.20 /
  root 0.05); HOLD (transient contact) snapshots are archived and measured but not reset to, because the smoke gate found 3 of 12 contact-holding
  restores lost the contact report after restore (valid rate 91.7 % < 95 %) — instruction §13.7: restrict to settled/contact-stable snapshots and
  report the limitation. The intended mixture with HOLD_BUCKET = True is:
  buckets  cov 0.60 : softmax(S / 0.3) over the archive with S(n) = 1/sqrt(1 + N_reset(key)) + 0.5 * 1/sqrt(1 + distinct out-edges(key))
                      (lambda_cov = 1, lambda_frontier = 0.5; lambda_err, lambda_unc, lambda_mpc, lambda_boundary INACTIVE = 0 — no model is loaded;
                      entries with >= 2 invalid restores are excluded = lambda_bad)
           hold 0.20 : uniform over HOLD entries whose tool-object contact was present (transient contact states)
           rand 0.15 : uniform over the archive
           root 0.05 : the root state
           empty bucket -> rand; per-entry reset cap RESET_CAP (6) -> entry excluded
  restore  u.set_state_dict(state), controller reset, ONE zero-action validation tick (charged, counted in val_ticks), then validation:
           object position within 5 mm and orientation within 3 deg of the archived measurement, |v| < 0.05 m/s for SETTLED entries, tool-object
           contact present after the tick (a second charged tick is allowed for HOLD entries, since a zero-impulse contact can be missing from the first report) for HOLD entries whose contact was present (transient mode preserved) — otherwise invalid restore (counted, entry penalised, resample,
           after 3 failures the root is used). Branch trajectories start AFTER the validation tick, so no training transition crosses a reset.
Node key = graph213 key (support cell | fixture gap bin | fixture-relative yaw bin) + tool contact present + contact height bin (low/mid/high
third of the object) + settled/moving; graph213 continuous fields (gap, com, tip ease, d_min) are kept as metadata.
Output = play36 format (index.json, sc_*.npz, rec_*.json, graph.json) + arch_<scene>.npz / arch_<scene>.json (snapshots + metadata, atomic) +
gr_stat in index.json (resets per bucket, invalid restores, transient resets, validation ticks, archive sizes, bytes).
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v36/play36gr.py --tool ycb:048_hammer --grasp 048_hammer:g0 --asset 008_pudding_box \
      --fixture step --ticks 12000 --seed 1 --out results/phase_3_6/play/GR/s1/<ctx>"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v36"); sys.path.insert(0, "scripts/v35"); sys.path.insert(0, "scripts/v31"); sys.path.insert(0, "scripts/v33")
import play36 as P36
import play35 as P35
import play31 as P31
import opportunistic_play.play.play29 as P29
from play31 import aggregate_pairs, wxyz_to_R, geodesic_deg, settle, PhysicalToolGeometry, PI
from opportunistic_play.phase35.env35 import make_rigid_env

CAT = P35.CAT; EX_PER_KEY = 4; RESET_CAP = 6; HOLD_BUCKET = False; BUCKETS = dict(cov=0.75, hold=0.0, rand=0.20, root=0.05) if not HOLD_BUCKET else dict(cov=0.60, hold=0.20, rand=0.15, root=0.05); TEMP = 0.3; TOL_P = 0.005; TOL_DEG = 3.0; TOL_V = 0.05
ENV_VERSION = "rigid_v2_inertia_floor_1e-3/play36gr_v1"


def to_np(x):
    if isinstance(x, dict):
        return {k: to_np(v) for k, v in x.items()}
    if torch.is_tensor(x):
        return x.detach().cpu().numpy().copy()
    return x


def flat(d, pre=""):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from flat(v, pre + k + "/")
        else:
            yield pre + k, np.asarray(v)


def to_torch(x, like):
    if isinstance(like, dict):
        return {k: to_torch(x[k], like[k]) for k in like}
    return torch.as_tensor(x).to(like.device, like.dtype) if torch.is_tensor(like) else x


class CollectorGR(P36.Collector36):
    def __init__(self, a, split, grasp):
        super().__init__(a, split, grasp); self.gr = {}

    def key36(self, u, m, sc, settled):
        n = self.node(u, m, sc, settled); cts = [c for c in u.tool_contacts() if c["role"] == "cube"]; touching = bool(cts); hb = "-"
        if touching:
            V = u.obj.world_vertices(wxyz_to_R(m["q"]), np.asarray(m["p"], float)); z0 = float(V[:, 2].min()); H = max(float(np.ptp(V[:, 2])), 1e-3); zc = float(np.mean([c["point"][2] for c in cts if c.get("point") is not None] or [z0])); hb = "lmh"[min(2, int(3 * (zc - z0) / H))] if np.isfinite(zc) else "-"
        n["key36"] = f"{n['key']}|{int(touching)}|{hb}|{int(settled)}"; n["touching"] = touching; n["contact_h"] = hb
        return n

    def sig(self, sc):
        return hashlib.sha256(json.dumps(dict(tool=self.a.tool, grasp=self.grasp["id"], T_GT=self.grasp["T_GT"], asset=self.a.asset, fixtures=sc["fixtures"], env=ENV_VERSION, catalog=CAT["sha256"]), sort_keys=True).encode()).hexdigest()[:16]

    def add_entry(self, arch, kind, state, node, m, scene, decision, rec_id):
        key = node["key36"]; n_same = sum(1 for e in arch if e["key"] == key)
        if n_same >= EX_PER_KEY:
            self.gr["evicted"] = self.gr.get("evicted", 0) + 1; return None
        e = dict(j=len(arch), key=key, kind=kind, node=node, p=[float(x) for x in m["p"]], q=[float(x) for x in m["q"]], v=float(np.linalg.norm(m["v"])), scene=scene, decision=decision, rec=rec_id, n_reset=0, invalid=0, state=state); arch.append(e); return e

    def sample(self, arch, rng, degree):
        ok = [e for e in arch if e["invalid"] < 2 and e["n_reset"] < RESET_CAP and (HOLD_BUCKET or e["kind"] != "hold")]
        if not ok:
            return arch[0], "root"
        r = rng.random(); b = "cov" if r < BUCKETS["cov"] else "hold" if r < BUCKETS["cov"] + BUCKETS["hold"] else "rand" if r < 1.0 - BUCKETS["root"] else "root"
        if b == "root":
            return arch[0], b
        if b == "hold":
            H = [e for e in ok if e["kind"] == "hold" and e["node"]["touching"]]
            if H:
                return H[int(rng.integers(len(H)))], b
            b = "rand"
        if b == "cov":
            keys = [e["key"] for e in ok]; nres = {k: sum(x["n_reset"] for x in arch if x["key"] == k) for k in set(keys)}
            S = np.array([1.0 / np.sqrt(1.0 + nres[e["key"]]) + 0.5 / np.sqrt(1.0 + len(degree.get(e["key"], set()))) for e in ok]); w = np.exp((S - S.max()) / TEMP); w /= w.sum()
            return ok[int(rng.choice(len(ok), p=w))], b
        return ok[int(rng.integers(len(ok)))], "rand"

    def restore(self, u, e, sc):
        u.set_state_dict(to_torch(e["state"], u.get_state_dict())); u.agent.controller.reset(); need_contact = bool(e["kind"] == "hold" and e["node"]["touching"]); n_tick = 0
        for _ in range(2 if need_contact else 1):
            # a transient contact at zero impulse may be missing from the contact report of the first tick after a restore; a second charged tick settles it
            u.step(torch.zeros(1, 7)); m = u.measure(); self.gr["val_ticks"] = self.gr.get("val_ticks", 0) + 1; n_tick += 1; touching = any(c["role"] == "cube" for c in u.tool_contacts())
            if touching or not need_contact:
                break
        dp = float(np.linalg.norm(np.asarray(m["p"], float) - np.asarray(e["p"]))); dq = float(geodesic_deg(wxyz_to_R(m["q"]), wxyz_to_R(np.asarray(e["q"])))); v = float(np.linalg.norm(m["v"]))
        ok = dp < TOL_P and dq < TOL_DEG and (v < TOL_V if e["kind"] in ("settled", "root") else True) and (touching if need_contact else True)
        return ok, m, dict(dp=round(dp, 4), dq=round(dq, 2), v=round(v, 3), touching=touching, ticks=n_tick)

    def run_scene(self, i):
        from opportunistic_play.planning.mpc28 import make_planner
        a = self.a; sc = self.scene(i); rng = np.random.default_rng(sc["seed"]); fx = [dict(name=f"fx{k}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for k, f in enumerate(sc["fixtures"])] or None; q = sc["q_start_xyzw"]
        env = make_rigid_env(a.tool, self.T_GT, grasp_width=self.grasp["width"], tool_collision=CAT["tools"][a.tool]["collision"], object_spec=self.spec, fixtures=fx); u = env.unwrapped; out_r, out_t = [], []
        stat = dict(decisions=0, invalid=0, acq_attempts=0, acq_ok=1, acq_ticks=0, drops=0, restores=0, teacher=0, teacher_complete=0, teacher_face=0, policy=0, uniform=0, face_changes=0, contact_loss=0, pivot_slip=0, val_ticks=0, resets=0, invalid_restores=0, transient_resets=0, b_cov=0, b_hold=0, b_rand=0, b_root=0, archive=0, keys=0); t0 = time.time()
        self.gr = dict(val_ticks=0, evicted=0); arch = []; degree = {}; sc["context_sig"] = self.sig(sc); val_log = []
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31)))
            for _ in range(3):
                u.step(torch.zeros(1, 7))
            if any(c["role"] in ("cube", "table", "fixture") for c in u.tool_contacts()):
                sc["start_valid"] = False; sc["init_status"] = "init_collision"; stat["invalid"] = 1; return sc, out_r, out_t, stat
            ok, _ = settle(env, u); m = u.measure(); start_valid = bool(ok) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4; sc["start_valid"] = start_valid; sc["grasp_id"] = self.grasp["id"]
            if not start_valid:
                stat["invalid"] = 1; return sc, out_r, out_t, stat
            self.g = PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3)); bx = u.fixture_geometry() if hasattr(u, "fixture_geometry") else None
            pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=False); pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; pl.gen.cfg.update(dict(arc_tip=True))
            root = self.add_entry(arch, "root", to_np(u.get_state_dict()), self.key36(u, m, sc, True), m, i, -1, None)
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                # ---- global reset (decision 0 starts at the root, which is the current state)
                if d > 0:
                    chosen = None
                    for _try in range(3):
                        e, b = self.sample(arch, rng, degree); stat["restores"] += 1; stat["resets"] += 1; stat["b_" + b] += 1; ok_r, m, info = self.restore(u, e, sc); e["n_reset"] += 1; val_log.append(dict(d=d, j=e["j"], kind=e["kind"], bucket=b, ok=ok_r, **info))
                        if ok_r:
                            chosen = e; stat["transient_resets"] += int(e["kind"] == "hold" and e["node"]["touching"]); break
                        e["invalid"] += 1; stat["invalid_restores"] += 1
                    if chosen is None:
                        stat["restores"] += 1; ok_r, m, info = self.restore(u, root, sc); val_log.append(dict(d=d, j=0, kind="root", bucket="fallback", ok=ok_r, **info))
                        if not ok_r:
                            break
                stat["val_ticks"] = self.gr["val_ticks"]
                m = u.measure(); self.g.update(m["T_GT"]); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); R_goal = self.intention(rng, Rc); pl.z_rest = pl.z_rest or float(m["p"][2]); saved = u.get_state_dict(); pl.gen.env_contact_normal = agg["n_w"][PI["step"]].copy() if bool(agg["active"][PI["step"]]) else None
                settled_now = np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15; n_src = self.key36(u, m, sc, settled_now); self.visits[n_src["key"]] = self.visits.get(n_src["key"], 0) + 1
                cands, kind = self.pool(pl, m, Rc, R_goal, bx, rng); ok_c = []
                for c in cands:
                    if self.walk(pl, c, m) is not None:
                        ok_c.append(c)
                    if len(ok_c) >= 2 * int(a.pool) // 3:
                        break
                if not ok_c:
                    continue
                sel = rng.choice(len(ok_c), min(int(a.k), len(ok_c)), replace=False); stat["decisions"] += 1
                for j in sel:
                    c = ok_c[int(j)]; prob = float(min(int(a.k), len(ok_c)) / len(ok_c)); stat["restores"] += 1
                    rec, tl, e1, e2 = self.rollout(pl, c, saved, R_goal, None, sc, False); stat["uniform"] += 1
                    m2 = u.measure(); settled2 = bool(rec["effect"]["rest"]) and rec["reason"] is None; n_dst = self.key36(u, m2, sc, settled2)
                    rec.update(scene=i, decision=d, kind=kind, group=f"{i}:{d}", grasp_id=self.grasp["id"], branch_source="uniform", sample_prob=prob, node_src=n_src, node_dst=n_dst, face_change=bool(n_src["cell"] != n_dst["cell"] and n_dst["settled"]), reset_from=(arch[0]["j"] if d == 0 else val_log[-1]["j"]), context_sig=sc["context_sig"])
                    stat["face_changes"] += int(rec["face_change"]); rec["bin"] = self.bin_of(rec); out_r.append(rec); self.counts[rec["bin"]] = self.counts.get(rec["bin"], 0) + 1
                    if rec["effect"]["contact"] > 0 or rng.random() < 0.2:
                        z = tl.arrays(); out_t.append({k: (z[k].astype(np.float32) if z[k].dtype == np.float64 else z[k]) for k in list(P29.SAVE) + [k for k in P31.TOOL_KEYS if k in z]})
                    self.edges.append(dict(src=n_src["key"], dst=n_dst["key"], source="uniform", scene=i, decision=d, face_change=rec["face_change"], reason=rec["reason"], ticks=rec["effect"]["ticks"] + rec["effect"]["settle_ticks"])); degree.setdefault(n_src["key36"], set()).add(n_dst["key36"])
                    if rec["reason"] is None:
                        if e2 is not None:
                            self.add_entry(arch, "settled", to_np(e2), n_dst, m2, i, d, len(out_r) - 1)
                        if e1 is not None:
                            # the HOLD state: measure it by restoring it once (charged as a validation tick) so that its node and contact flag are exact
                            u.set_state_dict(e1); u.agent.controller.reset(); u.step(torch.zeros(1, 7)); mh = u.measure(); self.gr["val_ticks"] += 1; stat["restores"] += 1
                            self.add_entry(arch, "hold", to_np(u.get_state_dict()), self.key36(u, mh, sc, False), mh, i, d, len(out_r) - 1)
                stat["val_ticks"] = self.gr["val_ticks"]
        finally:
            env.close()
        stat["archive"] = len(arch); stat["keys"] = len({e["key"] for e in arch}); stat["evicted"] = self.gr.get("evicted", 0)
        self._arch = arch; self._val_log = val_log
        return sc, out_r, out_t, stat


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--grasp", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--fixture", default="none")
    ap.add_argument("--ticks", type=int, default=12000); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", required=True); ap.add_argument("--pool", type=int, default=30); ap.add_argument("--k", type=int, default=8); ap.add_argument("--decisions", type=int, default=12)
    ap.add_argument("--settle", type=int, default=14); ap.add_argument("--scene-limit", type=float, default=600); ap.add_argument("--max-scenes", type=int, default=40); x = ap.parse_args()
    split = json.loads(P31.split_file().read_text()); grasp = CAT["grasps"][x.grasp]
    a = argparse.Namespace(asset=x.asset, tool=x.tool, seed=x.seed, pool=x.pool, k=x.k, decisions=x.decisions, settle=x.settle, scene_limit=x.scene_limit, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="U", fixture=x.fixture)
    out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = CollectorGR(a, split, grasp); a.arm = "GR"
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), tool=x.tool, grasp_id=x.grasp, T_GT=grasp["T_GT"], catalog_sha=CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="36gr", arm="GR", fixture=x.fixture, height_range_m=list(P36.H_RANGE), env_version=ENV_VERSION, buckets=BUCKETS, ex_per_key=EX_PER_KEY, reset_cap=RESET_CAP, inactive_terms=["err", "unc", "mpc", "boundary"]), episodes=[], scenes=[], seconds=0.0, counts={}, ticks=0, val_ticks=0, acq_ticks=0, restores=0, status="RUNNING", stat_total={}, archive_bytes=0)
    C.counts = dict(I.get("counts", {})); i = len(I["scenes"]); t_job = time.time(); gf = out / "graph.json"
    if gf.exists():
        G = json.loads(gf.read_text()); C.visits = G.get("visits", {}); C.edges = G.get("edges", [])
    while I["ticks"] < x.ticks and i < x.max_scenes:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(out / fn, **arrs)
        P29.atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in sc["fixtures"]]
        arch = getattr(C, "_arch", []); ab = 0
        if arch:
            P29.atomic_savez(out / f"arch_{i:05d}.npz", **{f"{e['j']}/{k}": v for e in arch for k, v in flat(e["state"])}); ab = (out / f"arch_{i:05d}.npz").stat().st_size
            P29.atomic_json(dict(context_sig=sc.get("context_sig"), entries=[{k: v for k, v in e.items() if k != "state"} for e in arch], validation=getattr(C, "_val_log", [])), out / f"arch_{i:05d}.json")
        I["episodes"] += [dict(file=fn, key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=x.grasp, grasp_split="catalog", height_m=sc["height_m"]) for j, z in enumerate(trajs)]
        n_t = sum(int(r["effect"]["ticks"] + r["effect"]["settle_ticks"]) for r in recs) + int(stat.get("val_ticks", 0)); I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=n_t)); I["ticks"] += n_t; I["val_ticks"] += int(stat.get("val_ticks", 0)); I["restores"] += stat["restores"]; I["counts"] = C.counts; I["seconds"] += time.time() - t0; I["archive_bytes"] += ab
        for k_, v_ in stat.items():
            I["stat_total"][k_] = I["stat_total"].get(k_, 0) + v_
        P29.atomic_json(dict(visits=C.visits, edges=C.edges, n_nodes=len(C.visits), n_edges=len(C.edges)), gf); P29.atomic_json(I, f); i += 1
        print(f"[play36gr {x.tool} {x.asset} {x.fixture} h={sc['height_m'] * 1000:.1f}mm] scene {i} valid={sc.get('start_valid')} decisions {stat['decisions']} recs {len(recs)} face {stat['face_changes']} resets {stat['resets']} invalid {stat['invalid_restores']} transient {stat['transient_resets']} archive {stat['archive']}/{stat['keys']} ticks {I['ticks']}/{x.ticks} wall {time.time() - t_job:.0f}s", flush=True)
    I["status"] = "COMPLETE"; P29.atomic_json(I, f); print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
