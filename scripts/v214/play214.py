"""Phase 2.14 goal-free play in one context (tool, object, fixture recipe) with the arms of DESIGN_214.json, built on the Phase 2.13 collector
(scripts/v213/play213.py -> play210b -> play29: proposal mixture, IK walk, closed-loop rollout, back-off, settling, per-tick logs, graph edges).
What is new (DESIGN_214 play.session):
  * one simulator per session: the fixture layout is realised once around scene 0's start pose (seed-determined, identical across arms); every
    later scene re-draws only the object start pose (set_start + reset in the same simulator), so every archived snapshot is restorable in the
    same geometry; 12 decisions per scene;
  * arms U / G0c as in Phase 2.13 (continue from one of the current K branch ends); Ua / Gg keep a global archive of full restorable snapshots of
    every settled branch end (graph214.archive) and continue from an archived snapshot (Ua uniform, Gg frozen priority softmax + epsilon);
  * arms Gt / Gts add cold-start transfer (graph214.transfer): while the context's charged ticks are below the frozen window, up to 4 transferred
    candidates per decision (frozen G0c graphs of the other primary contexts of the same seed), ranked by the frozen advantage predictor (or the
    descriptor baseline), competing for the 5 non-floor labelled slots against local candidates; Gts shuffles the source assignment.
Charged ticks (identical meaning for every arm) = ticks + settle ticks of every labelled branch; archive restores are counted separately.
Kill-safe: a finished scene is written atomically (rec / trace / ticks / states / graph / archive); resume continues with the next scene.
  python scripts/v214/play214.py --arm Gg --ctx T0-O0-i --seed 1 --out results/phase_2_14/play/Gg/s1/T0-O0-i
  python scripts/v214/play214.py --arm Gt --ctx T0-O0-i --seed 1 --out ... --library results/phase_2_14/play/G0c/s1 --sources T0-O1-ii ... --window 600 --rank predictor"""
import argparse, hashlib, importlib.util, json, math, os, sys, time
from pathlib import Path

import numpy as np
import torch
HERE = Path(__file__).resolve(); sys.path.insert(0, str(HERE.parents[2] / "src"))
_spec = importlib.util.spec_from_file_location("play213", HERE.parents[1] / "v213" / "play213.py"); play213 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(play213)
from opportunistic_play.bench210.fixtures210 import box_outline, footprint, poly_gap, realize
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.diag212.lab import atomic, play_args
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.scenes29 import env_fixtures, start_pose, world_hull
from opportunistic_play.graph213.binning import node_of
from opportunistic_play.graph213.graph_store import Graph, Library, align_matrix, ctx_distance, theta_from_canon
from opportunistic_play.graph213.telemetry import Telemetry, mem_ratio
from opportunistic_play.graph214.archive import Archive
from opportunistic_play.graph214.stats import load_stats
from opportunistic_play.graph214.transfer import Predictor, features as tfeatures
from opportunistic_play.planning.eval28 import settle
from opportunistic_play.play.play210 import note
from opportunistic_play.play.play29 import SAVE, atomic_savez

# Phase 2.15 reuses this collector with its own design file (P214_DESIGN)
D = json.load(open(os.environ.get("P214_DESIGN", "results/phase_2_14/DESIGN_214.json"))); P = D["play"]; PR = D["priority"]; flat_state, nest_state = play213.flat_state, play213.nest_state
# Gn (brief: novelty-only archive control) = Gg priority with the tipping and fixture terms zeroed
ARMS = ("U", "G0c", "Ua", "Gg", "Gn", "Gh", "Gt", "Gts", "Gt2", "Gt2s", "Gv", "Gvs", "Gf", "Gfs", "G0", "Uw", "Gvw", "G0cw", "G0cws"); ARCHIVE_ARMS = ("Ua", "Gg", "Gn", "Gh"); TRANSFER_ARMS = ("Gt", "Gts", "Gt2", "Gt2s"); CONT_ARMS = ("G0c", "Gt", "Gts", "Gt2", "Gt2s", "Gf", "Gfs", "G0", "G0cw", "G0cws")
STATS_ARMS = ("Gv", "Gvs", "Gf", "Gfs", "Gvw")                                            # second transfer study: statistics of source graphs (graph214.stats)
# Gh (user variant 17:40): G0c local chaining while a decision still finds a new node; otherwise jump to the best never-expanded archive entry (repeat penalty); TRANSFER_ARMS = ("Gt", "Gts"); CONT_ARMS = ("G0c", "Gt", "Gts", "G0")
PARENT213 = dict(U="U", G0c="G0c", Ua="U", Gg="U", Gn="U", Gh="U", Gt="G0c", Gts="G0c", Gt2="G0c", Gt2s="G0c", Gv="G0c", Gvs="G0c", Gf="G0c", Gfs="G0c", G0="G0", Uw="U", Gvw="G0c", G0cw="G0c", G0cws="G0c")
WEDGE_ARMS = ("Uw", "Gvw", "G0cw", "G0cws")
# Phase 2.15b: scoop / lever family for thin-end tools (p_scoop of the pool), arm G0cws
SCOOP_ARMS = ("G0cws",)                                                        # Phase 2.15: wedge family in the proposal mixture (p_wedge)                              # which Phase 2.13 arm supplies pool / labelled set / continuation rule


def cont_value(x, visits):
    """G0c continuation value (Phase 2.13): x = (rec, e1, e2, dst node)."""
    return 1.0 / np.sqrt(1.0 + visits.get(x[3]["key"], 0)) + 0.5 * min(x[3]["tip_ease"] / 3.0, 1.0) + 0.3 * float(x[3]["gap_bin"] in ("touch", "near")) - 0.5 * float(not x[3]["settled"])


class Collector214(play213.Collector213):
    def __init__(self, a, split, ctx, arm214="U", lib=None, predictor=None, window=0, out=None, stats=None):
        super().__init__(a, split, ctx, lib=None, arm213=PARENT213[arm214]); self.arm214 = arm214; self.stats = stats; self.env = None; self.u = None; self.fx_boxes = None; self.out = out
        self.glib = None; self.tlib = lib; self.pred = predictor; self.window = int(window); self.restores = 0; self.known = set(); self.dlog = []; self._cur_entry = None; self.tfunnel = []
        W = dict(PR["w"], w_t=0.0, w_f=0.0) if arm214 == "Gn" else PR["w"]
        self.archive = Archive(W, temperature=PR["temperature"], epsilon=PR["epsilon"], reservoir=5, visits_of=lambda key: self.graph.visits.get(key, 0)) if arm214 in ARCHIVE_ARMS else None
        self.obj_size = float(self.spec.get("size", 0.0) or 0.0); self.obj_mass = float(self.spec.get("mass", 0.0) or 0.0)

    # ------------------------------------------------------------------ scenes: fixed layout per session, new start pose per scene (seed-determined, arm-independent)
    def scene(self, i):
        s = int(hashlib.sha256(f"214:{self.a.seed}:{self.ctx['id']}:{i}".encode()).hexdigest(), 16) % (2 ** 31); rng = np.random.default_rng(s)
        for _ in range(400):
            ip, yaw, xy, Rs = start_pose(rng, self.entry, self.cfg); V = world_hull(self.V, Rs, xy)
            if self.ctx.get("fixture") == "none":                                  # Phase 2.15: fixture-free contexts (the recipe field is a placeholder)
                return dict(seed=s, n=0, arrangement="single", recipe=None, holdout=False, fixtures=[], pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={}, layout_turn=0, layout="none")
            if self.fx_boxes is None:
                bx, turn = realize(self.rec, V)
                if bx is None:
                    continue
                return dict(seed=s, n=len(bx), arrangement="single", recipe=self.rec["hash"], holdout=False, fixtures=bx, pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={}, layout_turn=turn, layout="realised")
            F = footprint(V)
            if all(poly_gap(F, box_outline(b)) >= 0.01 for b in self.fx_boxes):
                return dict(seed=s, n=len(self.fx_boxes), arrangement="single", recipe=self.rec["hash"], holdout=False, fixtures=self.fx_boxes, pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={}, layout_turn=self.layout_turn, layout="fixed")
        raise RuntimeError("no scene")

    # ------------------------------------------------------------------ transfer candidates (Gt / Gts) in the cold-start window
    def pool(self, pl, m, Rc, R_goal, fx, rng):
        from opportunistic_play.play.play210b import Collector210b
        if self.arm214 == "G0":                                                   # priority-4 arm: the Phase 2.13 G0 pool (own-edge retries) and labelled set
            return super().pool(pl, m, Rc, R_goal, fx, rng)
        out, kind = Collector210b.pool(self, pl, m, Rc, R_goal, fx, rng); extra = []
        if self.arm214 in WEDGE_ARMS and pl.gen.step is not None and float(getattr(self.a, "p_wedge", 0.0)) > 0:   # Phase 2.15: pool-level wedge quota (the pool's families come from dedicated generators, not sample_theta)
            from opportunistic_play.play.wedge215 import wedge_theta
            nw = int(round(float(self.a.p_wedge) * int(self.a.pool))); wc = []; tries = 0
            while len(wc) < nw and tries < 4 * nw:
                tries += 1; th = wedge_theta(pl.gen, m, rng)
                if th is not None:
                    c = pl.gen.instantiate(m, th, source="wedge")
                    if c is not None:
                        wc.append(c)
            if self.arm214 in SCOOP_ARMS and float(getattr(self.a, "p_scoop", 0.0)) > 0:
                from opportunistic_play.play.wedge215 import scoop_theta
                ns = int(round(float(self.a.p_scoop) * int(self.a.pool))); tries = 0; n0 = len(wc); n_th = 0
                while len(wc) - n0 < ns and tries < 4 * ns:
                    tries += 1; th = scoop_theta(pl.gen, m, rng)
                    if th is not None:
                        n_th += 1; c = pl.gen.instantiate(m, th, source="scoop")
                        if c is not None:
                            wc.append(c)
                print(f"[scoop] thin_end={pl.gen._thin_end} tries {tries} thetas {n_th} instantiated {len(wc) - n0}", flush=True)
            out = wc + out
        if self.arm214 in ("Gf", "Gfs") and self.stats is not None:               # Gf: walk the proposals whose family is useful in this state class first (weights logged)
            w = [self.stats.f(self._node, c["meta"].get("source")) for c in out]; order = np.argsort(-(np.asarray(w) + 0.05 * rng.random(len(out)))); out = [out[int(i)] for i in order]
            for c, wi in zip(out, [w[int(i)] for i in order]):
                c["meta"]["f_stat"] = round(float(wi), 3)
        led = dict(kind=kind, scene=self._scene_i, decision=self._dec_i, node=self._node["key"], mapped=[], own=[], window=bool(self.arm214 in TRANSFER_ARMS and self.charged < self.window))
        if led["window"] and self.tlib is not None and len(self.tlib):
            node = self._node; pref = lambda e: bool(e["labels"]["face_change"] or e["labels"]["env"] or e["labels"].get("cell_change", False)); scored = []
            for e in self.tlib.retrieve(node["cell"], node["gap_bin"], 12, rng, prefer=pref):
                fl = align_matrix(e["src"]["cell"], node["cell"]); al = None if fl is None else ("flip" if np.allclose(fl, np.diag(np.diag(fl))) else "swap"); th = theta_from_canon(e["theta_c"], pl.obj, self.perm, self.half_c, float(pl.obj.size), flip=fl); c = pl.gen.instantiate(m, th, source="gmap")
                dist = float(self.tlib.dist_of(e)); so = D["contexts"][e["eid"].split(":")[0]]["desc"]["obj"]; do = self.ctx["desc"]["obj"]; f = tfeatures(e, node, dist, max(so[:3]) / max(do[:3]), (so[3] + 1e-3) / (do[3] + 1e-3), al); s = self.pred.score(f, e, dist) if self.pred is not None else 0.0
                led["mapped"].append(dict(eid=e["eid"], src_cell=e["src"]["cell"], src_mode=e["mode"], align=al, inst=c is not None, ik=None, executed=False, score=round(float(s), 4), selected=False, displaced=None))
                if c is not None:
                    c["meta"]["g_from"] = e["eid"]; c["meta"]["map_k"] = len(led["mapped"]) - 1; c["meta"]["src_mode"] = e["mode"]; c["meta"]["t_score"] = float(s); scored.append(c)
            scored.sort(key=lambda c: -c["meta"]["t_score"]); extra = scored[:int(D["transfer"]["capacity"])]
        out = extra + out
        for k, c in enumerate(out):
            c["meta"]["_k213"] = k
        led["proposed"] = [dict(src=c["meta"].get("source"), g_from=c["meta"].get("g_from")) for c in out]; led["walked"] = {}; led["selected"] = None; led["pred"] = None; self.trace.append(led); self._led = led
        return out, kind

    def label_set(self, pl, cands, m, Rc, rng):
        if self.arm214 not in TRANSFER_ARMS or not self._led.get("window"):
            self.arm213 = "U"; sel = super().label_set(pl, cands, m, Rc, rng); self.arm213 = PARENT213[self.arm214]; return sel
        K = int(self.a.k); n = len(cands)
        if n <= K:
            sel = list(range(n)); self._led["selected"] = [cands[j]["meta"].get("_k213") for j in sel]; return sel
        loc = [i for i, c in enumerate(cands) if c["meta"].get("source") != "gmap"]; tr = [i for i, c in enumerate(cands) if c["meta"].get("source") == "gmap"]
        floor = int(P["uniform_floor"]); pick = [int(i) for i in rng.choice(loc, min(floor, len(loc)), replace=False)] if loc else []
        E = [e for e in self.graph.edges]; useful = sum(1 for e in E if e["labels"]["face_change"] or e["dst"]["key"] != e["src"]["key"]); p_local = (useful + 1.0) / (len(E) + 2.0)
        tr = sorted(tr, key=lambda i: -cands[i]["meta"]["t_score"]); rest = [i for i in loc if i not in pick]; rng.shuffle(rest); rest = list(rest)
        while len(pick) < K and (tr or rest):
            if tr and cands[tr[0]]["meta"]["t_score"] - p_local > 0.0:
                i = tr.pop(0); pick.append(int(i)); mk = cands[i]["meta"].get("map_k"); self._led["mapped"][mk].update(selected=True, displaced=bool(rest), adv=round(float(cands[i]["meta"]["t_score"] - p_local), 4))
            elif rest:
                pick.append(int(rest.pop(0)))
            else:
                i = tr.pop(0); pick.append(int(i)); mk = cands[i]["meta"].get("map_k"); self._led["mapped"][mk].update(selected=True, displaced=False, adv=round(float(cands[i]["meta"]["t_score"] - p_local), 4))
        self._led["selected"] = [cands[j]["meta"].get("_k213") for j in pick[:K]]; self._led["p_local"] = round(p_local, 4); return pick[:K]

    # ------------------------------------------------------------------ one scene with the archive hooks
    def run_scene(self, i):
        from opportunistic_play.planning.mpc28 import make_planner
        a = self.a; sc = self.scene(i)
        if self.env is None:
            self.fx_boxes = sc["fixtures"]; self.layout_turn = sc.get("layout_turn", 0); self.env = make_env(a.tool, step=False, object_spec=self.spec, fixtures=env_fixtures(sc) if sc["fixtures"] else None); self.u = self.env.unwrapped
        env, u = self.env, self.u; self._fx_now = sc["fixtures"]; self._scene_i = i; rng = np.random.default_rng(sc["seed"]); q = sc["q_start_xyzw"]; mask = self.g.fixed_aperture is not None; out_r = []; out_t = []; t0 = time.time()
        stat = dict(decisions=0, invalid=0, restores=0, archive_picks=0, local_picks=0, dead_ends=0, no_pool=0); self.states = {}; path = []; n0 = len(self.archive.entries) if self.archive is not None else 0
        u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31))); ok, _ = settle(env, u); m = u.measure(); start_valid = bool(ok) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4
        sc["start_valid"] = start_valid
        if not start_valid:
            stat["invalid"] = 1; return sc, out_r, out_t, stat
        pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False, p_wedge=(float(getattr(a, "p_wedge", 0.0)) if self.arm214 in WEDGE_ARMS else 0.0)), rng=rng, mask=mask); pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; bx = u.fixture_geometry()
        self._cur_entry = None
        for d in range(int(a.decisions)):
            if time.time() - t0 > float(a.scene_limit):
                break
            m = u.measure(); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); R_goal = self.intention(rng, Rc); pl.z_rest = pl.z_rest or float(m["p"][2]); saved = u.get_state_dict(); pl.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
            self._dec_i = d; self._node = node_of(u.obj, m, sc["fixtures"], self.perm, settled=np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15); self.graph.add_node_visit(self._node); self.states[d] = flat_state(saved); path.append(dict(decision=d, node=self._node, from_entry=(self._cur_entry["id"] if self._cur_entry else None)))
            self.known.add(self._node["key"]); src_key = self._node["key"]
            cands, kind = self.pool(pl, m, Rc, R_goal, bx, rng); free = not bool(agg["active"][PAIR_IDX["robot"]]) and np.linalg.norm(m["w"]) < 0.1; ok_c = []
            for c in cands:
                qp = self.walk(pl, c, m)
                if qp is not None:
                    ok_c.append((c, qp if free else None))
                if len(ok_c) >= 2 * int(a.pool) // 3:
                    break
            if not ok_c:
                stat["no_pool"] += 1
                if self.archive is not None and self._cur_entry is not None:
                    self.archive.note_expansion(self._cur_entry, 0, 0, True); stat["dead_ends"] += 1
                if self.archive is None or not self.archive.eligible():
                    break
                e, info = (self.archive.select_jump(rng) if self.arm214 == "Gh" else self.archive.select(rng, "uniform" if self.arm214 == "Ua" else "priority")); u.set_state_dict(nest_state(e["state"])); self.restores += int(info["restore"]); stat["restores"] += int(info["restore"]); self._cur_entry = e; self.dlog.append(dict(scene=i, decision=d, src=src_key, no_pool=True, pick=info)); continue
            sel = self.label_set(pl, [c for c, _ in ok_c], m, Rc, rng); self._ends = []; stat["decisions"] += 1
            for j in sel:
                c, qp = ok_c[int(j)]; rec, tl, e1, e2 = self.rollout(pl, c, saved, R_goal, qp, sc, mask); rec.update(scene=i, decision=d, kind=kind, group=f"{i}:{d}"); rec["bin"] = self.bin_of(rec); out_r.append(rec)
                if rec["effect"]["contact"] > 0 or rng.random() < 0.2:
                    z = tl.arrays(); out_t.append({k: z[k].astype(np.float32) if z[k].dtype == np.float64 else z[k] for k in SAVE})
            ends = self._ends; ok_e = [x for x in ends if x[2] is not None]; new_keys = {x[3]["key"] for x in ok_e} - self.known; self.known |= {x[3]["key"] for x in ok_e}
            dead = (not ok_e) or all(x[3]["key"] == src_key for x in ok_e)
            if self.archive is not None:
                ids = []
                for x in ok_e:
                    Rq = wxyz_to_R(np.asarray(x[0]["graph"]["q2"], float)); yaw = float(Rq.as_euler("zyx")[0]); ids.append(self.archive.add(x[3], flat_state(x[2]), dict(scene=i, decision=d, eid=x[0]["eid"], tick_key=x[0]["tick_key"]), self.charged, settled=bool(x[3]["settled"]), com=x[3]["com"], yaw=yaw))
                self.archive.mark_current(ids)
                if self._cur_entry is not None:
                    self.archive.note_expansion(self._cur_entry, len(ok_e), len(new_keys), dead); stat["dead_ends"] += int(dead)
            for x in ends:
                self.counts[x[0]["bin"]] = self.counts.get(x[0]["bin"], 0) + 1
            if self.arm214 in ARCHIVE_ARMS:
                if not self.archive.eligible():
                    break
                if self.arm214 == "Gh" and ok_e and new_keys:                     # productive step: keep chaining locally with the G0c rule
                    r = max(ok_e, key=lambda x: cont_value(x, self.graph.visits) + 1e-3 * rng.random()); e = next((z for z in self.archive.entries if z["prov"]["eid"] == r[0]["eid"]), None); info = dict(mode="local", key=r[3]["key"], restore=False, current=True, id=(e["id"] if e else None), new=len(new_keys))
                    if e is None:
                        e = self.archive.entries[-1]
                    self.archive.selections.append(dict(info))
                elif self.arm214 == "Gh":
                    e, info = self.archive.select_jump(rng)
                else:
                    e, info = self.archive.select(rng, "uniform" if self.arm214 == "Ua" else "priority")
                cur = next((x for x in ok_e if x[0]["eid"] == e["prov"]["eid"]), None)
                if cur is not None:
                    cur[0]["chosen"] = True; self.graph.edges[-len(ends) + ends.index(cur)]["chosen"] = True; stat["local_picks"] += 1; st = cur[1] if (cur[1] is not None and rng.random() < float(a.p_hold)) else cur[2]; u.set_state_dict(st)
                else:
                    stat["archive_picks"] += 1; stat["restores"] += 1; self.restores += 1; u.set_state_dict(nest_state(e["state"]))
                self._cur_entry = e; self.dlog.append(dict(scene=i, decision=d, src=src_key, n_ends=len(ok_e), new=len(new_keys), dead=dead, pick=info, archive=self.archive.stats()["entries"]))
                continue
            if not ok_e:
                break
            if self.arm214 in ("Gv", "Gvs", "Gvw") and rng.random() > 0.2:             # Gv: transferred state value + novelty, no hand-written tipping / fixture terms
                gv = lambda x: 2.0 * self.stats.v(x[3]) + 0.3 / np.sqrt(1.0 + self.graph.visits.get(x[3]["key"], 0)) - 0.5 * float(not x[3]["settled"])
                r = max(ok_e, key=lambda x: gv(x) + 1e-3 * rng.random()); r[0]["continue_value"] = round(float(gv(r)), 3); r[0]["stat_value"] = round(float(self.stats.v(r[3])), 3)
            elif self.arm214 in CONT_ARMS and rng.random() > 0.2:
                r = max(ok_e, key=lambda x: cont_value(x, self.graph.visits) + 1e-3 * rng.random()); r[0]["continue_value"] = round(float(cont_value(r, self.graph.visits)), 3)
            else:
                r = ok_e[int(rng.integers(len(ok_e)))]
            r[0]["chosen"] = True; self.graph.edges[-len(ends) + ends.index(r)]["chosen"] = True; stat["local_picks"] += 1; self.dlog.append(dict(scene=i, decision=d, src=src_key, n_ends=len(ok_e), new=len(new_keys), dead=dead, pick=dict(mode="local", key=r[3]["key"])))
            u.set_state_dict(r[1] if (r[1] is not None and rng.random() < float(a.p_hold)) else r[2])
        sc["path"] = path; sc["archive_new"] = (len(self.archive.entries) - n0) if self.archive is not None else 0; stat["wall"] = round(time.time() - t0, 1)
        return sc, out_r, out_t, stat

    def close(self):
        if self.env is not None:
            self.env.close(); self.env = None


class TLibrary(Library):
    """Library with the descriptor distance of each edge's source context (for the transfer features)."""

    def __init__(self, graphs, sims, dists, shuffle=False, seed=0):
        super().__init__(graphs, sims, shuffle=shuffle, seed=seed); self._dist = {}
        for g, d in zip(graphs, dists):
            for e in g.edges:
                self._dist[e["eid"]] = d

    def dist_of(self, e):
        return self._dist.get(e["eid"], 0.0)


def load_library(lib_dir, sources, ctx, shuffle, seed):
    G, S, Dd, used = [], [], [], []
    for s in sources:
        f = Path(lib_dir) / s / "graph.json"; idx = Path(lib_dir) / s / "index.json"
        if not f.exists() or not idx.exists() or json.loads(idx.read_text()).get("status") != "COMPLETE":
            continue
        g = Graph.load(json.loads(f.read_text())); d = ctx_distance(D["contexts"][s]["desc"], ctx["desc"])["total"]; G.append(g); S.append(float(np.exp(-d))); Dd.append(d); used.append(dict(ctx=s, edges=len(g.edges), dist=round(d, 3)))
    return TLibrary(G, S, Dd, shuffle=shuffle, seed=seed), used


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=ARMS); ap.add_argument("--ctx", required=True); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--budget", type=int, default=None); ap.add_argument("--out", required=True)
    ap.add_argument("--library", default=None); ap.add_argument("--sources", nargs="*", default=[]); ap.add_argument("--window", type=int, default=600, help="Gt/Gts: charged ticks of the cold-start window"); ap.add_argument("--rank", default="predictor", choices=["predictor", "descriptor"])
    ap.add_argument("--source-filter", default="all", choices=["all", "same_object", "same_tool"], help="Gt2: keep only sources sharing the destination's object (or tool)"); ap.add_argument("--predictor", default="results/phase_2_14/transfer/predictor.json"); ap.add_argument("--max-scenes", type=int, default=None); ap.add_argument("--decisions", type=int, default=None); ap.add_argument("--scene-limit", type=float, default=None); ap.add_argument("--p-wedge", type=float, default=0.4, help="Uw / Gvw: share of proposals drawn from the wedge family when a fixture is within reach"); ap.add_argument("--p-scoop", type=float, default=0.0, help="G0cws: share of the pool drawn from the scoop / lever family (thin-end tools, fixture within reach)"); x = ap.parse_args()
    ctx = D["contexts"][x.ctx]; budget = x.budget or ctx["budget"]; a = play_args(ctx["object"], ctx["tool"], "A", x.seed); a.select = "uniform"; a.fixtures = "train"; a.p_wedge = float(x.p_wedge); a.p_scoop = float(x.p_scoop); a.decisions = int(x.decisions or P["decisions"]); a.scene_limit = float(x.scene_limit or P["scene_limit"]); max_scenes = int(x.max_scenes or P["max_scenes"])
    split = json.loads(play213.split_file().read_text()); out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; tel = Telemetry(out / "resource_log.csv", f"{x.arm}/s{x.seed}/{x.ctx}")
    lib, used, pred, stats = None, [], None, None
    srcs = [s_ for s_ in x.sources if s_ != x.ctx and (x.source_filter == "all" or (x.source_filter == "same_object" and D["contexts"][s_]["object"] == ctx["object"]) or (x.source_filter == "same_tool" and D["contexts"][s_]["tool"] == ctx["tool"]))]
    if x.arm in TRANSFER_ARMS:
        lib, used = load_library(x.library, srcs, ctx, shuffle=(x.arm in ("Gts", "Gt2s")), seed=x.seed); pred = Predictor(x.predictor if x.rank == "predictor" else None, mode=x.rank)
    if x.arm in STATS_ARMS:
        stats, used = load_stats(x.library, srcs, shuffle=(x.arm in ("Gvs", "Gfs")), seed=x.seed); print("stats", stats.describe(), flush=True)
    C = Collector214(a, split, ctx, arm214=x.arm, lib=lib, predictor=pred, window=x.window, out=out, stats=stats)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), design_sha=D["sha256"], ctx=ctx, library=used, stats=(stats.describe() if stats is not None else None), parent_arm=PARENT213[x.arm], decisions=a.decisions, scene_limit=a.scene_limit), episodes=[], scenes=[], seconds=0.0, counts={}, ecount={}, tcount={}, ticks=0, restores=0, status="RUNNING")
    gf = out / "graph.json"
    if gf.exists():
        C.graph = Graph.load(json.loads(gf.read_text())); C.known = {e["src"]["key"] for e in C.graph.edges} | {e["dst"]["key"] for e in C.graph.edges}
    if C.archive is not None and (out / "archive.json").exists():
        C.archive = Archive.load(out / "archive.json", out, w=(dict(PR["w"], w_t=0.0, w_f=0.0) if x.arm == "Gn" else PR["w"]), temperature=PR["temperature"], epsilon=PR["epsilon"], reservoir=5, visits_of=lambda key: C.graph.visits.get(key, 0))
    C.counts = dict(I.get("counts", {})); C.ecount = dict(I.get("ecount", {})); C.tcount = dict(I.get("tcount", {})); C.charged = int(I["ticks"]); C.restores = int(I.get("restores", 0)); i = len(I["scenes"]); t_job = time.time(); base = float(I["seconds"])
    if I["scenes"]:
        C.fx_boxes = I["scenes"][0]["fixtures"]; C.layout_turn = I["scenes"][0].get("layout_turn", 0)
    try:
        while int(I["ticks"]) < budget and len(I["scenes"]) < max_scenes:
            r = mem_ratio()
            if r >= 0.85:
                I["status"] = "PAUSED_MEMORY"; atomic(f, I); print("memory critical", r, flush=True); break
            C.trace = []; C.ticklog = {}; C.dlog = []; t0 = time.time(); n_arch0 = len(C.archive.entries) if C.archive is not None else 0; sc, recs, trajs, stat = C.run_scene(i); note(C, recs); tel.ticks = C.charged
            arr = {f"{k}/{n}": np.asarray(v, np.float32) for k, lg in C.ticklog.items() for n, v in lg.items()}
            if arr:
                atomic_savez(out / f"ticks_{i:05d}.npz", **arr)
            if C.states:
                atomic_savez(out / f"states_{i:05d}.npz", **{f"{d}/{k}": v for d, st in C.states.items() for k, v in st.items()})
            tr = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
            if tr:
                atomic_savez(out / f"sc_{i:05d}.npz", **tr)
            I["episodes"] += [dict(file=f"sc_{i:05d}.npz", key=j, effector_id=ctx["tool"], n_ticks=int(len(z["action"])), fixtures=[dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]], scene=i) for j, z in enumerate(trajs)]
            atomic(out / f"trace_{i:05d}.json", C.trace); atomic(out / f"rec_{i:05d}.json", recs); atomic(out / f"dlog_{i:05d}.json", C.dlog); ticks = int(sum(r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0) for r in recs))
            if C.archive is not None:
                C.archive.save(out / f"archive_{i:05d}.npz", out / "archive.json", atomic_savez, atomic, new_from=n_arch0); I["archive"] = C.archive.stats()
            I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=ticks, play_version="2.14", arm=x.arm)); I["ticks"] = int(I["ticks"]) + ticks; I["seconds"] = base + time.time() - t_job; I["restores"] = int(C.restores)
            I["counts"] = C.counts; I["ecount"] = C.ecount; I["tcount"] = C.tcount; I["rss_peak_mb"] = round(tel.peak); atomic(gf, C.graph.state()); atomic(f, I); i += 1
            print(f"[{x.arm} s{x.seed} {x.ctx}] scene {i} ticks {I['ticks']}/{budget} edges {len(C.graph.edges)} nodes {len(C.graph.visits)} restores {C.restores} wall {I['scenes'][-1]['wall']}s rss {tel.peak:.0f}MB", flush=True)
    finally:
        C.close()
    if int(I["ticks"]) >= budget:
        I["status"] = "COMPLETE"
    atomic(f, I); tel.stop(); print("done", I["status"], len(I["scenes"]), "scenes", I["ticks"], "ticks", I["restores"], "restores", flush=True)


if __name__ == "__main__":
    main()
