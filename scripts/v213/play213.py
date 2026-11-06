"""Phase 2.13 goal-free play in one context (tool, object, fixture recipe) with the five arms of DESIGN_213.json, built on the unchanged Phase
2.10b collector (play210b.Collector210b: proposal mixture, IK walk, closed-loop rollout, back-off and settling). What is new:
  * every decision state is binned into a graph node (graph213.binning.node_of) and its full simulator state is saved (post-hoc oracle probes);
  * every executed branch becomes a verified edge of the context graph (graph213.graph_store.Graph): source node, canonical contact action, realised
    multi-label trace, settled destination node, charged ticks, replay pointer; proposals that were not executed stay in the proposal ledger;
  * arms G0 / G1 / G1s choose the labelled set and the branch to continue from with the graph (state-frontier + bridge), G1 / G1s add edges mapped
    from frozen source graphs (library_dir = this arm's finished earlier contexts); U and S are the Phase 2.10b / 2.12 arms, unchanged in policy.
Charged ticks are identical in meaning for every arm (ticks + settle ticks of every labelled branch). Kill-safe: a finished scene is written
atomically (rec / trace / ticks / states / graph); resume continues with the next scene.
  python scripts/v213/play213.py --arm G1 --ctx A-1-i --seed 1 --budget 12000 --out results/phase_2_13/play/G1/s1/A-1-i [--library results/phase_2_13/play/G1/s1 --sources B-1-i ...]"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
import torch
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))   # the src next to this script (a snapshot imports its own copy, not the working tree)
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.bench210b.atlas210b import features, mode_of
from opportunistic_play.common import split_file, wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX, aggregate_pairs
from opportunistic_play.diag212.lab import atomic, forces, play_args
from opportunistic_play.envs.cube_scene import make_env
from opportunistic_play.envs.scenes29 import env_fixtures, start_pose, world_hull
from opportunistic_play.graph213.binning import canon_perm, node_of
from opportunistic_play.graph213.graph_store import Graph, Library, align_matrix, ctx_distance, theta_from_canon, theta_to_canon
from opportunistic_play.graph213.telemetry import Telemetry, mem_ratio
from opportunistic_play.planning.eval28 import settle
from opportunistic_play.play.play210 import note
from opportunistic_play.play.play210b import Collector210b
from opportunistic_play.play.play29 import SAVE, atomic_savez

D = json.load(open("results/phase_2_13/DESIGN_213.json")); SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json")); P = D["play"]
PARENT = dict(U="A", S="E", G0="A", G1="A", G1s="A", G2="A", G2n="A", G0c="A", G0l="A", GS="E")
GRAPH_ARMS = ("G0", "G1", "G1s", "G2", "G2n", "G0l", "GS"); TIP_ARMS = ("G2", "G2n")                 # GRAPH_ARMS: own-edge retries in the pool + graph labelled set
CONT_ARMS = ("G0", "G1", "G1s", "G0c", "GS")                                                     # graph-frontier continuation rule (G0 value)
# Iteration round (post hoc, 2026-11-06 05:40): G0c = G0 continuation rule with the uniform labelled set (continuation-only ablation); G0l = G0 pool + labelled set
# with uniform random continuation (labelled-set-only ablation); GS = frozen atlas proposals (Phase 2.12 Ez pool, parent arm E) + G0 labelled set + G0 continuation.


def tip_prior(ease):
    """Calibrated from the seed 1-2 logs of the frozen arms (23:35, development data): P(tool-induced face change at a decision | tipping ease of the state)."""
    e = float(ease); return 0.01 if e < 1.3 else (0.25 if e < 2.5 else 0.55)


def flat_state(sd):
    out = {}
    for k, v in sd.items():
        if isinstance(v, dict):
            for kk, vv in flat_state(v).items():
                out[f"{k}/{kk}"] = vv
        else:
            out[k] = np.asarray(v.cpu().numpy() if torch.is_tensor(v) else v)
    return out


def nest_state(flat):
    out = {}
    for k, v in flat.items():
        d = out; parts = k.split("/")
        for p in parts[:-1]:
            d = d.setdefault(p, {})
        d[parts[-1]] = torch.as_tensor(np.asarray(v))
    return out


class Collector213(Collector210b):
    def __init__(self, a, split, ctx, lib=None, arm213="U"):
        a.arm = PARENT[arm213]; super().__init__(a, split); self.arm213 = arm213; self.ctx = ctx; self.rec = next(r for r in SP["fixtures"]["train"] if r["hash"] == ctx["recipe"]); self.glib = lib
        self.graph = Graph(ctx["id"], meta=dict(arm=arm213, seed=int(a.seed), tool=ctx["tool"], object=ctx["object"], fixture=ctx["fixture"])); self.trace = []; self.ticklog = {}; self._cur = None; self.states = {}; self.ledger = []
        self.perm, self.half_c = canon_perm(__import__("opportunistic_play.objects", fromlist=["ObjectModel"]).ObjectModel.from_spec(self.spec).hull); self.charged = 0
        if arm213 in ("S", "GS") and self.atlas is not None:
            self.atlas.update = lambda *args, **kw: None                      # frozen atlas (Phase 2.12 Ez): no online update from this context's outcomes

    # ------------------------------------------------------------------ scenes: the context's recipe around a random start; seed independent of the arm
    def scene(self, i):
        s = int(hashlib.sha256(f"213:{self.a.seed}:{self.ctx['id']}:{i}".encode()).hexdigest(), 16) % (2 ** 31); rng = np.random.default_rng(s)
        for _ in range(300):
            ip, yaw, xy, Rs = start_pose(rng, self.entry, self.cfg); V = world_hull(self.V, Rs, xy); bx, turn = realize(self.rec, V)
            if bx is None:
                continue
            return dict(seed=s, n=len(bx), arrangement="single", recipe=self.rec["hash"], holdout=False, fixtures=bx, pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={}, layout_turn=turn)
        raise RuntimeError("no scene")

    # ------------------------------------------------------------------ graph helpers
    def _feat(self, pl, th, m, Rc, fx):
        return features(th, Rc, m["p"], np.asarray(pl.obj.hull.vertices, float), np.asarray(pl.obj.hull.center_mass, float), float(pl.obj.size), [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in (fx or [])])

    def _edges_for(self, cell):
        """Edges whose source cell matches (own graph, plus the library for G1 / G1s), signed first then unsigned."""
        E = [e for e in self.graph.edges if e["src"]["cell"] == cell]
        if self.glib is not None:
            E += [e for gi, c, e in self.glib._src if c == cell]
        if len(E) < 4:
            u = cell.replace("+", "").replace("-", ""); E += [e for e in self.graph.edges if e["src"]["cell"] != cell and e["src"]["ucell"] == u]
            if self.glib is not None:
                E += [e for gi, c, e in self.glib._src if c != cell and c.replace("+", "").replace("-", "") == u]
        return E

    def _gpredict(self, pl, cands, m, Rc):
        """Graph kernel prediction per candidate (no world model): expected novelty of the reached node, expected tipping ease of the reached node, expected
        face-change probability; from edges of the same source cell. Unknown (no edges) -> novelty 1, ease = current, p_tip 0."""
        n = len(cands); node = self._node; E = self._edges_for(node["cell"]); fx = self._fx_now
        nov = np.ones(n); ease = np.full(n, node["tip_ease"]); ptip = np.zeros(n); known = np.zeros(n)
        if self.arm213 in TIP_ARMS:                                                  # family prior P(tip | unsigned cell, proposal family) over own + library edges (Laplace 1 / 20), then the kernel
            allE = list(self.graph.edges) + ([e for gi, c, e in self.glib._src] if self.glib is not None else []); uc = node["ucell"]; cnt = {}
            for e in allE:
                if e["src"]["ucell"] == uc:
                    c_ = cnt.setdefault(e["family"], [0, 0]); c_[0] += int(e["labels"]["face_change"] and e["labels"]["contact"]); c_[1] += 1
            base = tip_prior(node["tip_ease"])
            for i, c in enumerate(cands):
                fam = c["meta"].get("source"); a_, b_ = cnt.get(fam, [0, 0]); ptip[i] = (a_ + base) / (b_ + 1.0)
                if fam == "gmap":
                    ptip[i] = 0.5 if c["meta"].get("src_mode") == "tip" else ptip[i]
        if not E:
            return dict(nov=nov, ease=ease, ptip=ptip, known=known)
        F = np.asarray([e["f"] for e in E], np.float32); sd = F.std(0) + 1e-3; vis = np.array([1.0 / np.sqrt(1.0 + self.graph.visits.get(e["dst"]["key"], 0)) for e in E]); te = np.array([e["dst"]["tip_ease"] for e in E]); tp = np.array([float(e["labels"]["face_change"] and e["labels"]["contact"]) for e in E])
        for i, c in enumerate(cands):
            th = c["meta"].get("theta")
            if th is None or th.get("s") is None:
                continue
            f = self._feat(pl, th, m, Rc, fx); d = np.linalg.norm((F - f) / sd, axis=1); w = np.exp(-0.5 * d ** 2) + 1e-9; W = w.sum()
            nov[i] = (w @ vis) / W * min(1.0, W) + (1 - min(1.0, W)); ease[i] = (w @ te) / W; known[i] = W
            ptip[i] = ((w @ tp) + 2.0 * ptip[i]) / (W + 2.0) if self.arm213 in TIP_ARMS else (w @ tp) / W
        return dict(nov=nov, ease=ease, ptip=ptip, known=known)

    # ------------------------------------------------------------------ proposals: parent's mixture (+ atlas picks for S), then graph candidates first
    def pool(self, pl, m, Rc, R_goal, fx, rng):
        out, kind = super().pool(pl, m, Rc, R_goal, fx, rng); extra = []; led = dict(kind=kind, scene=self._scene_i, decision=self._dec_i, node=self._node["key"], mapped=[], own=[])
        if self.arm213 in GRAPH_ARMS:
            node = self._node; own = [e for e in self.graph.edges if e["src"]["cell"] == node["cell"] and e["labels"]["contact"]]
            own = sorted(own, key=lambda e: self.graph.visits.get(e["dst"]["key"], 0) - 3.0 * e["labels"]["face_change"] - 1.5 * e["labels"]["env"] + rng.random())[:int(P["n_own"])]
            for e in own:                                                        # retry (perturbed) an own edge that reached a rare node or a rare mode
                th = pl.gen.perturb_theta(theta_from_canon(e["theta_c"], pl.obj, self.perm, self.half_c, float(pl.obj.size), flip=align_matrix(e["src"]["cell"], node["cell"])), 0.5, rng); c = pl.gen.instantiate(m, th, source="gown")
                led["own"].append(dict(eid=e["eid"], inst=c is not None))
                if c is not None:
                    c["meta"]["g_from"] = e["eid"]; extra.append(c)
            if self.glib is not None and len(self.glib):
                tipa = self.arm213 in TIP_ARMS; pref = (lambda e: bool(e["labels"]["face_change"] and e["labels"]["contact"])) if tipa else (lambda e: bool(e["labels"]["face_change"] or e["labels"]["env"] or self.graph.visits.get(e["dst"]["key"], 0) == 0))
                for e in self.glib.retrieve(node["cell"], node["gap_bin"], 4 if tipa else int(P["n_map"]), rng, prefer=pref):
                    fl = align_matrix(e["src"]["cell"], node["cell"]); th = theta_from_canon(e["theta_c"], pl.obj, self.perm, self.half_c, float(pl.obj.size), flip=fl); c = pl.gen.instantiate(m, th, source="gmap")
                    led["mapped"].append(dict(eid=e["eid"], src_cell=e["src"]["cell"], src_mode=e["mode"], align=(None if fl is None else ("flip" if np.allclose(fl, np.diag(np.diag(fl))) else "swap")), inst=c is not None, ik=None, executed=False))
                    if c is not None:
                        c["meta"]["g_from"] = e["eid"]; c["meta"]["map_k"] = len(led["mapped"]) - 1; c["meta"]["src_mode"] = e["mode"]; extra.append(c)
        out = extra + out
        for k, c in enumerate(out):
            c["meta"]["_k213"] = k
        led["proposed"] = [dict(src=c["meta"].get("source"), g_from=c["meta"].get("g_from")) for c in out]; led["walked"] = {}; led["selected"] = None; led["pred"] = None; self.trace.append(led); self._led = led
        return out, kind

    def walk(self, pl, c, m):
        q = super().walk(pl, c, m); self._led["walked"][c["meta"].get("_k213")] = q is not None
        if c["meta"].get("map_k") is not None:
            self._led["mapped"][c["meta"]["map_k"]]["ik"] = q is not None
        return q

    # ------------------------------------------------------------------ labelled set
    def label_set(self, pl, cands, m, Rc, rng):
        if self.arm213 in ("U", "S", "G0c"):
            sel = super().label_set(pl, cands, m, Rc, rng); self._led["selected"] = [cands[int(j)]["meta"].get("_k213") for j in sel]; return sel
        K = int(self.a.k); n = len(cands)
        if n <= K:
            sel = list(range(n)); self._led["selected"] = [cands[j]["meta"].get("_k213") for j in sel]; return sel
        pr = self._gpredict(pl, cands, m, Rc); node = self._node; pick = [int(i) for i in rng.choice(n, int(P["uniform_floor"]), replace=False)]

        def take(order, k):
            for i in order:
                if k <= 0:
                    break
                if int(i) not in pick:
                    pick.append(int(i)); k -= 1
        mapped = [i for i, c in enumerate(cands) if c["meta"].get("source") == "gmap"]
        if self.arm213 in TIP_ARMS:                                                  # G2: 3 by predicted face-change probability now, 2 by the tipping prior of the predicted reached state, the rest by novelty
            nxt = np.array([tip_prior(x) for x in pr["ease"]]) + 0.5 * pr["ptip"]
            take(np.argsort(-(pr["ptip"] + 0.02 * rng.random(n))), 3); take(np.argsort(-(nxt + 0.02 * rng.random(n))), 2); take(np.argsort(-(pr["nov"] + 0.02 * rng.random(n))), K - len(pick))
            for i in range(n):
                cands[i]["meta"]["pred213"] = dict(nov=round(float(pr["nov"][i]), 3), ease=round(float(pr["ease"][i]), 3), ptip=round(float(pr["ptip"][i]), 3), known=round(float(pr["known"][i]), 3), nxt=round(float(nxt[i]), 3))
            self._led["selected"] = [cands[j]["meta"].get("_k213") for j in pick[:K]]; self._led["pred"] = dict(nov=pr["nov"].round(3).tolist(), ease=pr["ease"].round(3).tolist(), ptip=pr["ptip"].round(3).tolist())
            return pick[:K]
        if mapped:
            take([mapped[int(rng.integers(len(mapped)))]], 1)
        src = [c["meta"].get("source") for c in cands]; far = node["gap_bin"] not in ("touch",)
        bridge = pr["ease"] - node["tip_ease"] + 0.5 * pr["ptip"] + np.array([0.3 if (far and s in ("drive", "slide")) or (not far and s in ("brace", "pivot")) else 0.0 for s in src])
        take(np.argsort(-(bridge + 0.02 * rng.random(n))), int(P["bridge_slots"]))
        take(np.argsort(-(pr["nov"] + 0.02 * rng.random(n))), int(P["frontier_slots"]))
        take(np.argsort(-(pr["nov"] + 0.02 * rng.random(n))), K - len(pick))
        for i in range(n):
            cands[i]["meta"]["pred213"] = dict(nov=round(float(pr["nov"][i]), 3), ease=round(float(pr["ease"][i]), 3), ptip=round(float(pr["ptip"][i]), 3), known=round(float(pr["known"][i]), 3), bridge=round(float(bridge[i]), 3))
        self._led["selected"] = [cands[j]["meta"].get("_k213") for j in pick[:K]]; self._led["pred"] = dict(nov=pr["nov"].round(3).tolist(), ease=pr["ease"].round(3).tolist(), ptip=pr["ptip"].round(3).tolist())
        return pick[:K]

    # ------------------------------------------------------------------ rollout: per-tick log + the edge
    def rollout(self, pl, c, saved, R_goal, q_pre, sc, mask):
        env = pl.env
        if not getattr(env, "_wrapped213", False):
            orig = env.step; u = env.unwrapped

            def step(act):
                out = orig(act)
                if self._cur is not None:
                    mm = u.measure(); self._cur["qpos"].append(np.asarray(u.agent.robot.get_qpos()[0].cpu().numpy(), np.float32)); self._cur["p"].append(np.asarray(mm["p"], np.float32))
                    self._cur["q"].append(np.asarray(mm["q"], np.float32)); f = forces(mm); self._cur["Fr"].append(f["robot"] or [np.nan] * 7); self._cur["Fs"].append(f["step"] or [np.nan] * 7)
                return out
            env.step = step; env._wrapped213 = True
        self._cur = dict(qpos=[], p=[], q=[], Fr=[], Fs=[])
        rec, tl, e1, e2 = super().rollout(pl, c, saved, R_goal, q_pre, sc, mask)
        k = len(self.ticklog); self.ticklog[k] = self._cur; self._cur = None; rec["k213"] = c["meta"].get("_k213"); rec["tick_key"] = k; rec["decision_trace"] = len(self.trace) - 1
        for key in ("pred213", "g_from", "src_mode"):
            if key in c["meta"]:
                rec[key] = c["meta"][key]
        e = rec["effect"]; g = rec["graph"]; contact = e["contact"] > 0; mode = mode_of(g, e) if contact else "no contact"; m2 = dict(q=np.asarray(g["q2"], float), p=np.asarray(g["p2"], float))
        dst = node_of(pl.obj, m2, sc["fixtures"], self.perm, settled=bool(e["rest"]) and rec["reason"] is None); Rc = wxyz_to_R(np.asarray(g["q0"], float)); th = c["meta"]["theta"]
        f = self._feat(pl, th, dict(p=np.asarray(g["p0"], float)), Rc, sc["fixtures"]); hi = sum(1 for x in self.ticklog[k]["Fr"] if not np.isnan(x[0]) and x[0] > 45.0)
        edge = dict(src=dict(self._node), dst=dst, mode=mode, labels=dict(contact=bool(contact), env=bool(e["env"]), tip_onset=bool(e["tilt_peak"] >= 25.0), face_change=bool(e["tilt_settled"] >= 25.0), cell_change=bool(dst["cell"] != self._node["cell"]), seq=e["seq"], reason=rec["reason"]),
                    theta_c=theta_to_canon(th, self.perm, self.half_c, float(pl.obj.size)), theta=dict(rec["theta"], face=th.get("face"), psi=th.get("psi")), f=np.asarray(f, float).round(4).tolist(), tool=self.a.tool, family=c["meta"].get("source"), ticks=int(e["ticks"] + e.get("settle_ticks", 0)), force=round(float(e["force"]), 1), hi_force_ticks=int(hi),
                    tilt_peak=round(float(e["tilt_peak"]), 1), tilt_settled=round(float(e["tilt_settled"]), 1), scene=self._scene_i, decision=self._dec_i, tick_key=k, mapped_from=c["meta"].get("g_from"), src_mode=c["meta"].get("src_mode"), charged_before=int(self.charged), seed=int(self.a.seed))
        self.charged += edge["ticks"]; edge["charged_after"] = int(self.charged); rec["eid"] = self.graph.add_edge(edge); self._ends.append((rec, e1, e2, dst))
        if c["meta"].get("map_k") is not None:
            self._led["mapped"][c["meta"]["map_k"]].update(executed=True, mode=mode, same_mode=(mode == c["meta"].get("src_mode")), face_change=bool(e["tilt_settled"] >= 25.0))
        return rec, tl, e1, e2

    # ------------------------------------------------------------------ one scene (play29.Collector.run_scene with graph hooks; the physics, IK walk and rules are the parent's)
    def run_scene(self, i):
        from opportunistic_play.planning.mpc28 import make_planner
        a = self.a; sc = self.scene(i); self._fx_now = sc["fixtures"]; self._scene_i = i; rng = np.random.default_rng(sc["seed"]); fx = env_fixtures(sc); q = sc["q_start_xyzw"]; env = make_env(a.tool, step=False, object_spec=self.spec, fixtures=fx); u = env.unwrapped
        mask = self.g.fixed_aperture is not None; out_r = []; out_t = []; t0 = time.time(); stat = dict(decisions=0, invalid=0); self.states = {}; path = []
        try:
            u.set_start(np.array([*sc["xy"], 0.03]), np.array([q[3], q[0], q[1], q[2]]), 0.0); env.reset(seed=int(rng.integers(1 << 31))); ok, _ = settle(env, u); m = u.measure(); start_valid = bool(ok) and abs(m["p"][0]) < 0.4 and abs(m["p"][1]) < 0.4
            sc["start_valid"] = start_valid
            if not start_valid:
                stat["invalid"] = 1; return sc, out_r, out_t, stat
            pl = make_planner("oracle", env, u, self.g, u.obj, a.tool, None, None, dict(candidates=a.k, frac_arc=0.7, frac_chain=0.0, frac_direct=0.0, w_library=0.0, w_chain=0.0, rising=True, fixture_set=True, min_turn=True, fly_turn=True, mem=False), rng=rng, mask=mask); pl.reset(); pl.gen.H = 60; pl.gen.mpc_mode = True; bx = u.fixture_geometry() if fx else None
            for d in range(int(a.decisions)):
                if time.time() - t0 > float(a.scene_limit):
                    break
                m = u.measure(); agg = aggregate_pairs(m); Rc = wxyz_to_R(m["q"]); R_goal = self.intention(rng, Rc); pl.z_rest = pl.z_rest or float(m["p"][2]); saved = u.get_state_dict(); pl.gen.env_contact_normal = agg["n_w"][PAIR_IDX["step"]].copy() if bool(agg["active"][PAIR_IDX["step"]]) else None
                self._dec_i = d; self._node = node_of(u.obj, m, sc["fixtures"], self.perm, settled=np.linalg.norm(m["v"]) < 0.02 and np.linalg.norm(m["w"]) < 0.15); self.graph.add_node_visit(self._node); self.states[d] = flat_state(saved); path.append(dict(decision=d, node=self._node))
                cands, kind = self.pool(pl, m, Rc, R_goal, bx, rng); free = not bool(agg["active"][PAIR_IDX["robot"]]) and np.linalg.norm(m["w"]) < 0.1; ok_c = []
                for c in cands:
                    qp = self.walk(pl, c, m)
                    if qp is not None:
                        ok_c.append((c, qp if free else None))
                    if len(ok_c) >= 2 * int(a.pool) // 3:
                        break
                if not ok_c:
                    break
                sel = self.label_set(pl, [c for c, _ in ok_c], m, Rc, rng); self._ends = []; stat["decisions"] += 1
                for j in sel:
                    c, qp = ok_c[int(j)]; rec, tl, e1, e2 = self.rollout(pl, c, saved, R_goal, qp, sc, mask); rec.update(scene=i, decision=d, kind=kind, group=f"{i}:{d}"); rec["bin"] = self.bin_of(rec); out_r.append(rec)
                    if rec["effect"]["contact"] > 0 or rng.random() < 0.2:
                        z = tl.arrays(); out_t.append({k: z[k].astype(np.float32) if z[k].dtype == np.float64 else z[k] for k in SAVE})
                ends = self._ends; ok_e = [x for x in ends if x[2] is not None]
                if not ok_e:
                    break
                if self.arm213 in TIP_ARMS and rng.random() > 0.2:                   # G2: continue where a face change is most likely next (tipping prior of the reached state, library tip rate of its cell), novelty second
                    def tval(x):
                        uc = x[3]["ucell"]; allE = [e for e in self.graph.edges if e["src"]["ucell"] == uc] + ([e for gi, c, e in self.glib._src if e["src"]["ucell"] == uc] if self.glib is not None else [])
                        emp = (sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in allE) + tip_prior(x[3]["tip_ease"])) / (len(allE) + 1.0)
                        return 2.0 * max(tip_prior(x[3]["tip_ease"]), emp) + 0.4 / np.sqrt(1.0 + self.graph.visits.get(x[3]["key"], 0)) + 0.2 * float(x[3]["gap_bin"] in ("touch", "near")) - 0.5 * float(not x[3]["settled"])
                    r = max(ok_e, key=lambda x: tval(x) + 1e-3 * rng.random()); r[0]["continue_value"] = round(float(tval(r)), 3)
                elif self.arm213 in CONT_ARMS and rng.random() > 0.2:      # continue from the branch end with the highest frontier value (graph only, no oracle)
                    val = lambda x: 1.0 / np.sqrt(1.0 + self.graph.visits.get(x[3]["key"], 0)) + 0.5 * min(x[3]["tip_ease"] / 3.0, 1.0) + 0.3 * float(x[3]["gap_bin"] in ("touch", "near")) - 0.5 * float(not x[3]["settled"])
                    r = max(ok_e, key=lambda x: val(x) + 1e-3 * rng.random()); r[0]["continue_value"] = round(float(val(r)), 3)
                elif self.arm213 == "S" and rng.random() > 0.2:                        # Phase 2.10b active rule: rarest effect bin
                    r = min(ok_e, key=lambda x: self.counts.get(x[0]["bin"], 0) + rng.random())
                else:
                    r = ok_e[int(rng.integers(len(ok_e)))]
                for x in ends:
                    self.counts[x[0]["bin"]] = self.counts.get(x[0]["bin"], 0) + 1
                r[0]["chosen"] = True; self.graph.edges[-len(ends) + ends.index(r)]["chosen"] = True
                u.set_state_dict(r[1] if (r[1] is not None and rng.random() < float(a.p_hold)) else r[2])
        finally:
            env.close()
        sc["path"] = path
        return sc, out_r, out_t, stat


def load_library(lib_dir, sources, ctx, shuffle, seed, min_ticks=None):
    """Frozen source graphs of finished contexts (graph.json), similarity-weighted by the descriptor distance to the destination context."""
    G, S, used = [], [], []
    for s in sources:
        f = Path(lib_dir) / s / "graph.json"; idx = Path(lib_dir) / s / "index.json"
        if not f.exists() or not idx.exists() or json.loads(idx.read_text())["ticks"] < (min_ticks if min_ticks is not None else D["contexts"][s]["budget"]):
            continue
        g = Graph.load(json.loads(f.read_text())); d = ctx_distance(D["contexts"][s]["desc"], ctx["desc"])["total"]; G.append(g); S.append(float(np.exp(-d))); used.append(dict(ctx=s, edges=len(g.edges), dist=d, w=round(float(np.exp(-d)), 3)))
    return Library(G, S, shuffle=shuffle, seed=seed), used


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=list(PARENT)); ap.add_argument("--ctx", required=True); ap.add_argument("--seed", type=int, required=True); ap.add_argument("--budget", type=int, default=None); ap.add_argument("--out", required=True)
    ap.add_argument("--library", default=None, help="directory with this arm's finished contexts (G1 / G1s)"); ap.add_argument("--sources", nargs="*", default=[]); ap.add_argument("--max-scenes", type=int, default=40); ap.add_argument("--lib-min-ticks", type=int, default=None, help="smoke tests only: accept source graphs below their budget"); ap.add_argument("--scene-limit", type=float, default=None, help="per-scene wall-clock cap in s (default: the Phase 2.10b 150 s)"); x = ap.parse_args()
    ctx = D["contexts"][x.ctx]; budget = x.budget or ctx["budget"]; a = play_args(ctx["object"], ctx["tool"], "A", x.seed); a.select = "active" if x.arm == "S" else "uniform"; a.fixtures = "train"
    if x.scene_limit is not None:
        a.scene_limit = float(x.scene_limit)
    split = json.loads(split_file().read_text()); out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; tel = Telemetry(out / "resource_log.csv", f"{x.arm}/s{x.seed}/{x.ctx}")
    lib, used = (load_library(x.library, x.sources, ctx, shuffle=(x.arm == "G1s"), seed=x.seed, min_ticks=x.lib_min_ticks) if (x.arm in ("G1", "G1s", "G2") and x.library) else (None, []))
    C = Collector213(a, split, ctx, lib=lib, arm213=x.arm)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), design_sha=D["sha256"], ctx=ctx, library=used, parent_arm=PARENT[x.arm]), episodes=[], scenes=[], seconds=0.0, counts={}, ecount={}, tcount={}, ticks=0, status="RUNNING")
    gf = out / "graph.json"
    if gf.exists():
        C.graph = Graph.load(json.loads(gf.read_text()))
    C.counts = dict(I.get("counts", {})); C.ecount = dict(I.get("ecount", {})); C.tcount = dict(I.get("tcount", {})); C.charged = int(I["ticks"]); i = len(I["scenes"]); t_job = time.time(); base = float(I["seconds"])
    if C.atlas is not None:
        C.atlas.restore(I.get("atlas_b"))
    while int(I["ticks"]) < budget and len(I["scenes"]) < x.max_scenes:
        r = mem_ratio()
        if r >= 0.85:
            I["status"] = "PAUSED_MEMORY"; atomic(f, I); print("memory critical", r, flush=True); break
        C.trace = []; C.ticklog = {}; t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); note(C, recs); tel.ticks = C.charged
        arr = {f"{k}/{n}": np.asarray(v, np.float32) for k, lg in C.ticklog.items() for n, v in lg.items()}
        if arr:
            atomic_savez(out / f"ticks_{i:05d}.npz", **arr)
        if C.states:
            atomic_savez(out / f"states_{i:05d}.npz", **{f"{d}/{k}": v for d, st in C.states.items() for k, v in st.items()})
        tr = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if tr:
            atomic_savez(out / f"sc_{i:05d}.npz", **tr)
        I["episodes"] += [dict(file=f"sc_{i:05d}.npz", key=j, effector_id=ctx["tool"], n_ticks=int(len(z["action"])), fixtures=[dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]], scene=i) for j, z in enumerate(trajs)]
        atomic(out / f"trace_{i:05d}.json", C.trace); atomic(out / f"rec_{i:05d}.json", recs); ticks = int(sum(r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0) for r in recs))
        I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=ticks, play_version="2.13", arm=x.arm)); I["ticks"] = int(I["ticks"]) + ticks; I["seconds"] = base + time.time() - t_job
        I["counts"] = C.counts; I["ecount"] = C.ecount; I["tcount"] = C.tcount; I["rss_peak_mb"] = round(tel.peak)
        if C.atlas is not None:
            I["atlas_b"] = C.atlas.state()
        atomic(gf, C.graph.state()); atomic(f, I); i += 1
        print(f"[{x.arm} s{x.seed} {x.ctx}] scene {i} ticks {I['ticks']}/{budget} edges {len(C.graph.edges)} nodes {len(C.graph.visits)} wall {I['scenes'][-1]['wall']}s rss {tel.peak:.0f}MB", flush=True)
    if int(I["ticks"]) >= budget:
        I["status"] = "COMPLETE"
    atomic(f, I); tel.stop(); print("done", I["status"], len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
