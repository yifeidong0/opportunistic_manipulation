"""Phase 5.1 play collectors on the fixed box system (CLAUDE_INSTRUCTIONS_51 §5–8): ONE simulator environment per run, a persistent archive of
restorable states, an append-only registry (phase51/registry51: state / transition / reset / proposal / charge records), the behavioral
descriptor and hierarchical density index (desc51 / density51), the executed-transition graph (graph51), a persistent state–action novelty
cache and a bounded verification queue. The physical machinery is the Phase 5 collector unchanged (scripts/v5/play5.py -> play41 / play311 /
play38: fixed system, roots, restore validation, exec311 executors, record schema, shards).
Arms (same asset, physics, root eligibility, primitive library, safety checks, charged-tick accounting and seed schedule):
  U51     uniform: reset new root 0.2 / uniform archive 0.8 (play311 U), K uniform library draws (20 % random interaction)
  G0c51   local continuation: continue from a child that produced a NEW graph node, else a random successful child, else (p 0.1) a new root
  GR51    global graph reset: play311 arm G2 reset scoring (inverse visits x macro deficit + continuation bonus) and G2 family weighting
  M51     matched siblings: play41 / play5 arm M (milestone resets, K = 8 siblings: base + perturbations + one independent draw)
  Cov51   coverage only: low-density source selection (archive or constructed reset) + under-sampled action strata + novelty cache
  Conn51  connectivity only: frontier / bridge / reverse targets on the executed graph + novelty cache (uniform archive reset otherwise)
  Ours51  coverage 35 / connectivity 35 / boundary 20 / fresh 10 % with the persistent novelty cache and the verification queue
  Ours51-noDedup  Ours51 with duplicate suppression disabled (efficiency control)
Charged ticks = root validation + restore validation + every executed branch (aborted ones included) + verification repeats (reported separately).
  P39_CTX=p51 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \\
    python scripts/v51/play51.py --arm Ours51 --seed 0 --ticks 2000 --out results/phase_5_1/runs/dev/Ours51_s0"""
import argparse, hashlib, json, os, shutil, sys, time
from collections import defaultdict, deque
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v5"); sys.path.insert(0, "scripts/v41"); sys.path.insert(0, "scripts/v311"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v39"); sys.path.insert(0, "scripts/v38"); sys.path.insert(0, "scripts/v36")
import play5 as P5
P41 = P5.P41; P311 = P5.P311; P38 = P5.P38; P39 = P5.P39
from play36gr import to_np, to_torch
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs, label_modes
from opportunistic_play.envs.robot_controller import DT
from opportunistic_play.phase311.exec311 import EXEC311_SHA, VERSIONS, make_prim
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, propose
from opportunistic_play.phase51 import desc51 as D, density51 as DEN, graph51 as GR
from opportunistic_play.phase51.registry51 import Registry

PLAY51_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]; ORIG_ROOTGEN311 = P311.RootGen311                # Collector5.__init__ replaces P311.RootGen311 by the fixed-pose RootGen5; constructed resets need the original families
ARMS = ("U51", "G0c51", "GR51", "M51", "Cov51", "Conn51", "Ours51", "Ours51-noDedup")
MIX = dict(Ours51=dict(coverage=0.35, connectivity=0.35, boundary=0.20, fresh=0.10), Cov51=dict(coverage=0.90, fresh=0.10), Conn51=dict(connectivity=0.90, fresh=0.10))
MIX["Ours51-noDedup"] = MIX["Ours51"]
CFG = dict(k=4, k_matched=8, p_rand=0.2, p_construct=0.10, reach_bonus=0.5, construct_families=("face", "near_step", "seated", "partial", "balanced", "edge_near", "edge_over"), cand_draws=12, novelty_tries=12, verify_max_repeats=1, verify_budget_frac=0.05, min_disk_gb=1.5, archive_reset_cap=6, g0c_root_p=0.1, snapshot_every=1, cost_aware=True, cost_prior_ticks=50.0)
# Repairs registered 2026-11-24 19:12 after the first development pass (RESULTS_51 §C): R1 verification queue 0.15 -> 0.05 of the budget, 2 -> 1 repeat;
# R2 cost-aware family weighting for the new arms (coverage per CHARGED tick is the registered objective): weight / running mean charged ticks of the family.
# R3 (registered 19:17 after dev2): coverage-source mechanism — constructed-reset share of the coverage bucket 0.35 -> 0.10 and a +0.5 score bonus for
# root-reachable archive states (spec §12 row 1: 'shift development mixture from constructed coverage roots to bridge attempts'); R1's cap is enforced on the expected cost.
FAMS_LIB = ("slide", "poke", "yawarc", "seat", "hpivot", "tpivot", "recontact", "to_edge", "eflip5")
STRATA = ("interior", "edge", "corner", "lower", "upper")


def disk_free_gb(p):
    return shutil.disk_usage(p).free / 1e9


class Collector51(P5.Collector5):
    def __init__(self, a, split, grasp, arm, run_dir, seed, budget, families, dedup=True):
        super().__init__(a, split, grasp, "B"); self.arm = arm; self.run = Path(run_dir); self.run.mkdir(parents=True, exist_ok=True); self.seed = int(seed); self.budget = int(budget); self.dedup = dedup; self.fams = tuple(families)
        self.reg = Registry(self.run, f"{arm}s{seed}"); self.den = DEN.DensityIndex(); self.cache = dict(keys=defaultdict(int), vecs=defaultdict(list)); self.cache_file = self.run / "cache.json"
        self.states = {}; self.transitions = []; self.arch = []; self.entry_of_state = {}; self.node_new = set(); self.macro_seen = set(); self.vq = deque(); self.charged = 0; self.charged_verify = 0; self.charged_roots = 0; self.charged_restore = 0
        self.shard = dict(recs=[], trajs=[], i=0); self.index = None; self.rng = np.random.default_rng(1_000_003 * self.seed + 51); self.t0 = time.time(); self.bucket_counts = defaultdict(int); self.entry_fail = 0; self.decisions = 0
        P311.FAMS311 = self.fams
        if self.cache_file.exists():
            c = json.loads(self.cache_file.read_text()); self.cache["keys"].update(c["keys"]); self.cache["vecs"].update({k: [np.asarray(x) for x in v] for k, v in c["vecs"].items()})

    # ------------------------------------------------------------------ descriptor of the live state
    def describe(self, m, prev_agg=None):
        agg = aggregate_pairs(m); modes, _ = label_modes(prev_agg if prev_agg is not None else agg, agg, m["w"], DT); return D.phi(m, agg, modes, self.obj, self.bx, self.edge_y, self.perm), agg

    def new_state(self, m, origin, parent_tr=None, valid=True, restore_ok=True, prev_agg=None, save_snapshot=True):
        d, agg = self.describe(m, prev_agg); sid = self.reg.next_id("state"); ref = None; h = None
        if save_snapshot:
            st = to_np(self.u.get_state_dict()); h = D.snapshot_hash(st); ref = self.reg.save_snapshot(h, st)
        rec = dict(state_id=sid, source_scene=self.scene_i, full_snapshot_ref=ref, snapshot_hash=h, phi_raw=d, phi_discrete=dict(cell=[D.cell_key(d, r) for r in range(3)], cell_red=[D.cell_key(d, r, reduced=True) for r in range(3)], partition=D.partition_key(d), node=GR.node_id(d)), origin=origin, parent_transition_id=parent_tr, physical_validity=bool(valid), restore_validity=bool(restore_ok), tick=self.charged)
        self.reg.append("state", rec); self.states[sid] = rec; self.den.add(d, episode=sid, root=self.root_id, origin=origin); return rec, d, agg

    # ------------------------------------------------------------------ archive (restorable sources)
    def add_arch(self, srec, m, kind, root_id, parent_j=None):
        node = self.node(self.u, m, kind in ("settled", "root"), self.bx, bool(aggregate_pairs(m)["active"][PI["robot"]]), kind == "handoff")
        e = dict(j=len(self.arch), key=node["key38"], kind=kind, node=node, p=[float(x) for x in m["p"]], q=[float(x) for x in m["q"]], v=float(np.linalg.norm(m["v"])), scene=self.scene_i, decision=self.decisions, rec=None, parent=parent_j, root=root_id, n_reset=0, invalid=0, err=None, state=to_np(self.u.get_state_dict()), state_id=srec["state_id"], d=srec["phi_raw"], node51=srec["phi_discrete"]["node"], fams_done=set(), after_face_change=False)
        self.arch.append(e); self.entry_of_state[srec["state_id"]] = e; self.visits[node["key38"]] = self.visits.get(node["key38"], 0) + 0; return e

    def ok_entries(self):
        return [e for e in self.arch if e["invalid"] < 2 and e["n_reset"] < CFG["archive_reset_cap"]]

    # ------------------------------------------------------------------ roots and constructed states
    def new_root(self, family="ordinary"):
        gen = self.RG if family == "ordinary" else self.RGc; fam = family
        for _ in range(6):
            rec, snap = gen.sample(fam, self.a.tool); self.charged += int(rec["val_ticks"]); self.charged_roots += int(rec["val_ticks"]); self.reg.append("charge", dict(kind="root_validation", family=fam, ticks=int(rec["val_ticks"]), accepted=bool(snap is not None), tick=self.charged))
            if snap is not None:
                m = self.u.measure(); self.root_id = f"root{len(self.roots)}"; self.roots.append(dict(rec, j=len(self.roots)))
                srec, d, agg = self.new_state(m, "canonical_root" if family == "ordinary" else "constructed_reset"); srec["root_family"] = fam; e = self.add_arch(srec, m, "root", self.root_id); self._in_c = bool(agg["active"][PI["robot"]]); return e, m
        return None, None

    # ------------------------------------------------------------------ restore
    def restore_entry(self, e, bucket, scores=None):
        stat = dict(val_ticks=0); ok, m = self.restore(self.u, e, stat); self.charged += stat["val_ticks"]; self.charged_restore += stat["val_ticks"]; self.root_id = e["root"]
        self.reg.append("reset", dict(reset_id=self.reg.next_id("reset"), selected_state_id=e["state_id"], selection_bucket=bucket, selection_score=scores or {}, restore_ok=bool(ok), cost_ticks=stat["val_ticks"], tick=self.charged)); self.reg.append("charge", dict(kind="restore_validation", ticks=stat["val_ticks"], ok=bool(ok), tick=self.charged))
        if ok:
            self._in_c = bool(aggregate_pairs(m)["active"][PI["robot"]])
        return ok, m

    # ------------------------------------------------------------------ graph view
    def graph(self):
        return GR.build(list(self.states.values()), self.transitions, res=D.FREEZE["node_res_index"])

    # ------------------------------------------------------------------ source selection per arm
    def select_source(self, rng):
        """-> (entry or None for a new canonical root, bucket, scores, construct_family or None)."""
        arm = self.arm; ok = self.ok_entries()
        if arm == "U51":
            if rng.random() < 0.2 or not ok:
                return None, "root", {}, None
            return ok[int(rng.integers(len(ok)))], "rand", {}, None
        if arm == "M51":
            self.a.arm = "M"; e, b = self.pick311(self.arch, rng, "M"); return e, b, {}, None
        if arm == "GR51":
            self.a.arm = "G2"; e, b = P311.Collector311.pick311(self, self.arch, rng, "G2"); return e, b, {}, None
        if arm == "G0c51":
            if rng.random() < CFG["g0c_root_p"] or not ok:
                return None, "root", {}, None
            if self.last_children:
                new = [c for c in self.last_children if c["j"] in self.node_new_entries]; pick = new if new else self.last_children; e = pick[int(rng.integers(len(pick)))]; return e, "continue_new" if new else "continue_rand", {}, None
            return ok[int(rng.integers(len(ok)))], "rand", {}, None
        mix = MIX[arm]; r = rng.random(); acc = 0.0; bucket = "fresh"
        for k, v in mix.items():
            acc += v
            if r < acc:
                bucket = k; break
        if bucket == "fresh" or not ok:
            return None, "fresh", {}, None
        if bucket == "coverage":
            if rng.random() < CFG["p_construct"]:
                fam = self.pick_construct_family(rng); return None, "coverage_construct", dict(family=fam), fam
            reach = self.reach_nodes(); S = np.array([self.den.cell_score(e["d"]) + (CFG["reach_bonus"] if e["node51"] in reach else 0.0) for e in ok]); w = np.exp((S - S.max()) / 0.3); w /= w.sum(); i = int(rng.choice(len(ok), p=w)); return ok[i], "coverage", dict(score=float(S[i]), max=float(S.max()), reachable=bool(ok[i]["node51"] in reach)), None
        if bucket == "connectivity":
            tgt = self.connectivity_target(rng)
            if tgt is not None:
                return tgt
            return ok[int(rng.integers(len(ok)))], "connectivity_rand", {}, None
        if bucket == "boundary":
            tgt = self.boundary_target(rng)
            if tgt is not None:
                return tgt
            return ok[int(rng.integers(len(ok)))], "boundary_rand", {}, None
        return None, "fresh", {}, None

    def reach_nodes(self):
        """Nodes reachable from canonical roots by executed edges (cached per decision)."""
        if getattr(self, "_reach_dec", -1) == self.decisions and hasattr(self, "_reach"):
            return self._reach
        G, node_of, roots, lost = self.graph(); _, self._reach = GR.metrics(G, roots); self._reach_dec = self.decisions; return self._reach

    def pick_construct_family(self, rng):
        """Constructed-reset family with the least occupancy of its label so far (registered proxy): face -> other support faces, near_step /
        seated -> fixture contact, partial / balanced -> transient tilted, edge_* -> overhang."""
        cnt = defaultdict(int)
        for s in self.states.values():
            d = s["phi_raw"]; cnt["face"] += int(d["support"] != "-c2" and d["support"] != "+c2"); cnt["near_step"] += int(d["fixture"]); cnt["seated"] += int(d["fixture"] and d["stable"]); cnt["partial"] += int(not d["stable"]); cnt["balanced"] += int(not d["stable"] and d["table"]); cnt["edge_near"] += int((d["edge_margin"] or 1.0) < 0.03); cnt["edge_over"] += int((d["overhang"] or 0.0) > 0.0)
        fams = [f for f in CFG["construct_families"] if f != "seated" or self.bx]; w = np.array([1.0 / (1.0 + cnt[f]) for f in fams]); w /= w.sum(); return str(rng.choice(fams, p=w))

    def connectivity_target(self, rng):
        G, node_of, roots, lost = self.graph(); ok = self.ok_entries()
        if not G.number_of_nodes():
            return None
        r = rng.random()
        if r < 0.4:
            fr = GR.frontier_nodes(G, roots, max_out=2); cand = [e for e in ok if e["node51"] in set(fr)]
            if cand:
                e = cand[int(rng.integers(len(cand)))]; return e, "conn_frontier", dict(node=e["node51"]), None
        if r < 0.7:
            comps = GR.components_without_bridge(G, roots); _, reach = GR.metrics(G, roots); reached = [e for e in ok if e["node51"] in reach]
            if comps and reached:
                comp = comps[int(rng.integers(len(comps)))]; tgt = [e for e in ok if e["node51"] in comp]
                if tgt:
                    t = tgt[int(rng.integers(len(tgt)))]; vt = D.continuous_vector(t["d"]); i = int(np.argmin([np.linalg.norm(D.continuous_vector(e["d"]) - vt) for e in reached])); e = reached[i]; self.goal_target = t["d"]; return e, "conn_bridge", dict(target_state=t["state_id"]), None
        rev = GR.missing_reverse(G)
        if rev:
            a, b = rev[int(rng.integers(len(rev)))]; src = [e for e in ok if e["node51"] == b]; dst = [e for e in self.arch if e["node51"] == a]
            if src and dst:
                self.goal_target = dst[0]["d"]; return src[int(rng.integers(len(src)))], "conn_reverse", dict(edge=[a, b]), None
        return None

    def boundary_target(self, rng):
        by = defaultdict(list)
        for t in self.transitions:
            by[t["source_state_id"]].append(t)
        mixed = [sid for sid, ts in by.items() if len(ts) >= 2 and (len({bool(t.get("face_change")) for t in ts}) > 1 or len({bool(t["object_lost"]) for t in ts}) > 1 or len({t.get("end_in_contact") for t in ts}) > 1) and sid in self.entry_of_state]
        mixed = [s for s in mixed if self.entry_of_state[s]["invalid"] < 2 and self.entry_of_state[s]["n_reset"] < CFG["archive_reset_cap"]]
        if not mixed:
            return None
        sid = mixed[int(rng.integers(len(mixed)))]; ts = by[sid]; base = ts[int(rng.integers(len(ts)))]; self.boundary_base = base["full_action_parameters"]; return self.entry_of_state[sid], "boundary", dict(source=sid, base=base["transition_id"]), None

    # ------------------------------------------------------------------ proposals
    def draw(self, fam, m, geom, rng, goal=None):
        if fam == "rand":
            return self.one("rand", m, geom, self.obj, self.bx, rng)
        if goal is not None and fam in ("slide", "poke"):
            com = np.asarray(m["p"], float) + wxyz_to_R(m["q"]).apply(np.asarray(self.obj.hull.center_mass, float)); dv = np.asarray(goal["p"][:2], float) - com[:2]; ang = np.arctan2(dv[1], dv[0]) + np.radians(rng.uniform(-20, 20)); us = propose(fam, m, geom, self.obj, self.bx, rng, n=1, d_w=np.array([np.cos(ang), np.sin(ang), 0.0])); return [dict(x, tag=x.get("tag", fam)) for x in us]
        if goal is not None and fam == "yawarc":
            from opportunistic_play.phase311.yaw311 import propose_yawarc
            from scipy.spatial.transform import Rotation as R
            rv = (R.from_rotvec(goal["rotvec"]) * wxyz_to_R(m["q"]).inv()).as_rotvec(); yaw = float(np.degrees(rv[2])); us = propose_yawarc(m, geom, self.obj, self.bx, rng, signs=(1.0 if yaw >= 0 else -1.0,), per_sign=1, phis_deg=(float(np.clip(abs(yaw), 20, 110)),)); return [dict(x, tag=x.get("tag", fam)) for x in us]
        return self.one(fam, m, geom, self.obj, self.bx, rng)

    def stratum_of(self, u, m):
        if "s" not in u:
            return "none"
        Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); f, uv, el = D.object_patch(np.asarray(u["s"], float), D.canon_perm(self.obj.hull)[1], self.perm); z = (Rc.apply(np.asarray(u["s"], float)) + p)[2]; V = self.obj.world_vertices(Rc, p); z0, z1 = float(V[:, 2].min()), float(V[:, 2].max())
        return el if el != "interior" else ("lower" if z < z0 + 0.4 * (z1 - z0) else "upper")

    def propose_set(self, m, geom, rng, bucket, e, K):
        """K proposals at the restored state. Baseline arms: inherited behaviour. New arms: family weights (uniform or under-sampled at the source
        node), contact strata, goal-directed draws for bridge / reverse targets, boundary perturbations, novelty cache with bounded resampling."""
        arm = self.arm; src_cell = e["node51"] if e is not None else "root"; props = []; w = self.fam_weights(m, self.obj, self.bx, (e["node"]["cell"] + "|" + str(int(e["node"]["touching"]))) if e is not None else None)
        if arm in ("M51", "U51", "G0c51", "GR51"):                                                          # inherited proposers; logged as accepted proposals (they have no cache)
            if arm == "M51":
                self.a.arm = "M"; out = self.propose_branch(m, geom, self.obj, self.bx, rng, K, script_fam=None, node_key=None)
            else:
                self.a.arm = "G2" if arm == "GR51" else "U"; out = P311.Collector311.propose_branch(self, m, geom, self.obj, self.bx, rng, K, script_fam=None, node_key=None)
            res = []
            for u in out:
                key, vec = D.action_signature(u, src_cell, None, VERSIONS.get(u["family"], PRIMS38_SHA)); prior = self.cache["vecs"].get(f"{src_cell}|{u['family']}", []); dmin = float(min([np.linalg.norm(vec - v) for v in prior] + [np.inf]))
                self.reg.append("proposal", dict(proposal_id=self.reg.next_id("proposal"), source_state_id=(e["state_id"] if e is not None else None), source_cell=src_cell, bucket=bucket, family=u["family"], signature=key, status="accepted", nearest_prior_distance=(None if not np.isfinite(dmin) else round(dmin, 3)), exact_duplicate=bool(self.cache["keys"].get(key, 0) > 0), tick=self.charged)); res.append((u, "accepted", key, vec))
            return res
        fams = [f for f in w if w[f] > 0]; pr = np.array([w[f] for f in fams], float)
        if bucket.startswith("coverage") or bucket.startswith("fresh") or arm == "Cov51":
            done = e["fams_done"] if e is not None else set(); pr = np.array([(0.3 if f in done else 1.0) * w[f] for f in fams]) if bucket != "fresh" else pr
        if CFG.get("cost_aware") and bucket != "fresh":                                                  # R2: expected novelty per expected charged tick (running mean duration per family, prior 50 ticks)
            cost = {f: CFG["cost_prior_ticks"] for f in fams}; cnt = defaultdict(int); tot = defaultdict(float)
            for t in self.transitions:
                cnt[t["primitive_family"]] += 1; tot[t["primitive_family"]] += float(t["duration_ticks"])
            for f in fams:
                if cnt[f]:
                    cost[f] = (tot[f] + CFG["cost_prior_ticks"]) / (cnt[f] + 1)
            pr = pr * np.array([CFG["cost_prior_ticks"] / cost[f] for f in fams])
        pr = pr / pr.sum(); goal = getattr(self, "goal_target", None) if bucket in ("conn_bridge", "conn_reverse") else None; base = getattr(self, "boundary_base", None) if bucket == "boundary" else None
        strata = list(STRATA); rng.shuffle(strata); tries = 0; chosen_keys = set(); chosen_vecs = []; self._g_body = wxyz_to_R(m["q"]).inv().apply(np.array([0.0, 0.0, 1.0]))
        while len(props) < K and tries < CFG["novelty_tries"] * K:
            tries += 1
            if base is not None:
                u, pert = self.perturb(dict(base), self.obj, rng); u = dict(u, tag=u.get("tag", u["family"]), pert=pert, boundary=True)
            else:
                fam = "rand" if (rng.random() < CFG["p_rand"] and bucket in ("fresh",)) else str(rng.choice(fams, p=pr)); want = strata[len(props) % len(strata)]; u = None
                for _ in range(4):
                    us = self.draw(fam, m, geom, rng, goal=goal)
                    if not us:
                        break
                    u = us[0]
                    if self.stratum_of(u, m) == want or fam in ("rand", "yawarc", "eflip5", "to_edge"):
                        break
                if u is None:
                    continue
            key, vec = D.action_signature(u, src_cell, None, VERSIONS.get(u["family"], PRIMS38_SHA)); ck = f"{src_cell}|{u['family']}"; prior = self.cache["vecs"].get(ck, []); dmin = float(min([np.linalg.norm(vec - v) for v in prior] + [np.inf])); status = "accepted"
            if self.dedup and not u.get("boundary"):
                if key in chosen_keys or self.cache["keys"].get(key, 0) > 0:
                    status = "skipped_as_duplicate"
                elif dmin < D.FREEZE["novelty_threshold"] or any(np.linalg.norm(vec - v) < D.FREEZE["novelty_threshold"] for v in chosen_vecs):
                    status = "skipped_as_duplicate"
            elif self.dedup and u.get("boundary") and key in chosen_keys:
                status = "skipped_as_duplicate"
            self.reg.append("proposal", dict(proposal_id=self.reg.next_id("proposal"), source_state_id=(e["state_id"] if e is not None else None), source_cell=src_cell, bucket=bucket, family=u["family"], signature=key, status=status, nearest_prior_distance=(None if not np.isfinite(dmin) else round(dmin, 3)), tick=self.charged))
            if status == "accepted":
                props.append((u, status, key, vec)); chosen_keys.add(key); chosen_vecs.append(vec)
        return props

    # ------------------------------------------------------------------ execution of one proposal
    def execute(self, e, m, geom, u, key, vec, saved, bucket, verify_of=None):
        rec, tr, end = P311.run_primitive311(self.env, self.u, geom, self.obj, self.bx, dict(u), saved); tid = self.reg.next_id("transition"); fam = u["family"]
        if rec["endpoint"] == "entry_fail":
            self.entry_fail += 1; self.reg.append("proposal", dict(proposal_id=self.reg.next_id("proposal"), source_state_id=e["state_id"], source_cell=e["node51"], bucket=bucket, family=fam, signature=key, status="infeasible", reason=rec.get("reason"), tick=self.charged)); return None, None
        n = int(rec["charged"]); self.charged += n
        if verify_of is not None:
            self.charged_verify += n
        self.reg.append("charge", dict(kind="verification" if verify_of else "discovery", family=fam, ticks=n, endpoint=rec["endpoint"], tick=self.charged))
        m2 = self.u.measure(); lost = rec["endpoint"] in ("lost", "safety"); agg_prev = None
        if tr is not None and len(tr["tokens"]):
            tok = tr["tokens"][-2] if len(tr["tokens"]) > 1 else tr["tokens"][-1]; agg_prev = dict(active=tok[:, 0] > 0.5, J=np.expm1(tok[:, 16]), x_c=tok[:, 1:4], v_rel_t=tok[:, 15], v_pt=np.zeros(3))
        srec, d2, agg2 = self.new_state(m2, "reached", parent_tr=tid, valid=not lost, restore_ok=(end is not None), prev_agg=None, save_snapshot=(end is not None and not lost))
        fc = bool(e["node"]["cell"] != self.node(self.u, m2, bool(rec["effect"].get("rest")) and rec["safety"] is None and not rec.get("handoff"), self.bx, bool(agg2["active"][PI["robot"]]), rec.get("handoff", False))["cell"] and bool(rec["effect"].get("rest")))
        macro = (D.partition_key(e["d"]), D.partition_key(d2)); new_macro = macro not in self.macro_seen; self.macro_seen.add(macro)
        trec = dict(transition_id=tid, source_state_id=e["state_id"], destination_state_id=srec["state_id"], primitive_family=fam, tag=u.get("tag", fam), executor_version=rec.get("version"), exec311=EXEC311_SHA, full_action_parameters={k: (np.asarray(v, float).round(6).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in u.items() if k != "pert"}, pert=u.get("pert"),
                    shard=dict(file=f"sc_{self.shard['i']:05d}.npz", traj=len(self.shard["trajs"])), effect=rec["effect"], duration_ticks=n, ticks_core=int(rec["ticks"]), termination_reason=f"{rec['endpoint']}:{rec.get('reason')}", object_lost=bool(lost), safety_abort=bool(rec["safety"] is not None), end_in_contact=bool(rec["end"]["in_contact"]), face_change=fc, macro=list(macro), new_macro=new_macro,
                    source_action_signature=key, accepted_for_discovery=(verify_of is None), verification_group_id=verify_of, bucket=bucket, boundary_probe=bool(u.get("boundary")), tick_at_end=self.charged, wall=time.time() - self.t0)
        self.reg.append("transition", trec); self.transitions.append(trec)
        rec.update(scene=self.scene_i, decision=self.decisions, root=e["root"], parent=e["j"], bucket=bucket, node_src=e["key"], face_change=fc, arm=self.arm, transition_id=tid, state_id=srec["state_id"]); self.shard["recs"].append(rec)
        if tr is not None:
            self.shard["trajs"].append({k: (v.astype(np.float32) if hasattr(v, "dtype") and v.dtype == np.float64 else v) for k, v in tr.items()}); rec["traj"] = len(self.shard["trajs"]) - 1
        ent = None
        if end is not None and not lost:
            kind = "handoff" if rec.get("handoff") else ("transient" if (bool(agg2["active"][PI["robot"]]) or not bool(rec["effect"].get("rest"))) else "settled"); ent = self.add_arch(srec, m2, kind, e["root"], e["j"]); ent["after_face_change"] = fc; ent["rec"] = len(self.shard["recs"]) - 1
            if srec["phi_discrete"]["node"] not in self.nodes_seen:
                self.node_new_entries.add(ent["j"])
            self.nodes_seen.add(srec["phi_discrete"]["node"]); self.degree.setdefault(e["key"], set()).add(ent["key"]); self.visits[ent["key"]] = self.visits.get(ent["key"], 0) + 1
        e["fams_done"].add(fam); self.macro_fams.setdefault(e["node"]["cell"] + "|" + str(int(e["node"]["touching"])), set()).add(fam); self.cache["keys"][key] += 1; self.cache["vecs"][f"{e['node51']}|{fam}"].append(vec)
        if verify_of is None and self.arm in ("Ours51", "Ours51-noDedup") and (fc or new_macro) and CFG["verify_max_repeats"] > 0:
            self.vq.append(dict(entry=e, u=dict(u), key=key, vec=vec, repeats=CFG["verify_max_repeats"], of=tid, why="face_change" if fc else "new_macro", expect=n))
        return trec, ent

    # ------------------------------------------------------------------ shards / ledger
    def flush_shard(self, final=False):
        P29 = P38.P29
        if not self.shard["recs"]:
            return
        i = self.shard["i"]; arrs = {f"{j}/{k}": v for j, z in enumerate(self.shard["trajs"]) for k, v in z.items()}
        if arrs:
            P29.atomic_savez(self.run / f"sc_{i:05d}.npz", **arrs)
        P29.atomic_json(self.shard["recs"], self.run / f"rec_{i:05d}.json"); F = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in self.bx]
        self.index["episodes"] += [dict(file=f"sc_{i:05d}.npz", key=j, effector_id=self.a.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i, grasp_id=self.grasp["id"], grasp_split="catalog", height_m=self.sc["height_m"]) for j, z in enumerate(self.shard["trajs"])]
        self.index["scenes"].append(dict({k: v for k, v in self.sc.items()}, n_rec=len(self.shard["recs"]), shard=i, charged=self.charged)); self.shard = dict(recs=[], trajs=[], i=i + 1); self.save_index(final)

    def save_index(self, final=False):
        P29 = P38.P29; self.index.update(ticks=self.charged, charged=dict(total=self.charged, roots=self.charged_roots, restore=self.charged_restore, verification=self.charged_verify, discovery=self.charged - self.charged_roots - self.charged_restore - self.charged_verify), seconds=time.time() - self.t0, decisions=self.decisions, entry_fail=self.entry_fail, states=len(self.states), transitions=len(self.transitions), archive=len(self.arch), buckets=dict(self.bucket_counts), density=self.den.summary(), status="COMPLETE" if final else "RUNNING", shard_i=self.shard["i"])
        P29.atomic_json(self.index, self.run / "index.json"); tmp = self.cache_file.with_suffix(".tmp"); tmp.write_text(json.dumps(dict(keys=dict(self.cache["keys"]), vecs={k: [np.asarray(x).round(4).tolist() for x in v] for k, v in self.cache["vecs"].items()}))); os.replace(tmp, self.cache_file)

    # ------------------------------------------------------------------ resume from the registry
    def resume(self):
        S = self.reg.load("state"); T = self.reg.load("transition")
        if not S:
            return False
        for s in S:
            self.states[s["state_id"]] = s; self.den.add(s["phi_raw"], episode=s["state_id"], root=s.get("root", "r"), origin=s["origin"])
        self.transitions = T; C_ = self.reg.load("charge"); self.charged = int(sum(int(c["ticks"]) for c in C_)); self.charged_roots = int(sum(int(c["ticks"]) for c in C_ if c["kind"] == "root_validation")); self.charged_restore = int(sum(int(c["ticks"]) for c in C_ if c["kind"] == "restore_validation")); self.charged_verify = int(sum(int(c["ticks"]) for c in C_ if c["kind"] == "verification"))
        self.decisions = int(self.index.get("decisions", 0)); self.shard["i"] = len(list(self.run.glob("rec_*.json"))); self.index["ticks"] = self.charged
        n_ok = 0
        for s in S:
            if s.get("full_snapshot_ref") and s["physical_validity"]:
                try:
                    st = self.reg.load_snapshot(s["full_snapshot_ref"]); self.u.set_state_dict(to_torch(st, self.u.get_state_dict())); self.u.agent.controller.reset(); m = self.u.measure(); kind = "root" if s["origin"] in ("canonical_root", "constructed_reset") else ("transient" if not s["phi_raw"]["stable"] else "settled"); self.root_id = s.get("root", "r0"); e = self.add_arch(s, m, kind, self.root_id); self.nodes_seen.add(s["phi_discrete"]["node"]); n_ok += 1
                except Exception:
                    pass
        for t in T:
            self.macro_seen.add(tuple(t["macro"]))
            e = self.entry_of_state.get(t["source_state_id"])
            if e is not None:
                e["fams_done"].add(t["primitive_family"])
        print(f"[play51 {self.arm}] resumed: {len(S)} states ({n_ok} restorable), {len(T)} transitions, charged {self.charged}", flush=True); return True

    # ------------------------------------------------------------------ main loop
    def run_all(self, k):
        a = self.a; self.scene_i = 0; self.sc = self.scene5(self.seed); P39._cur["phys"] = self.phys5; fx = [dict(name=f"fx{i}", center=f["center"], half=f["half"], yaw=f.get("yaw", 0.0), mu=f.get("mu", 0.6)) for i, f in enumerate(self.sc["fixtures"])]
        self.env = P38.make_rigid_env(a.tool, self.T_GT, grasp_width=self.grasp["width"], tool_collision="coacd", object_spec=self.spec, fixtures=fx); self.u = self.env.unwrapped; self.env.reset(seed=int(self.sc["seed"])); u = self.u; self.obj = u.obj; self.perm = D.canon_perm(self.obj.hull)[0]
        self.bx = [dict(center=b["center"], half=b["half"], yaw=b.get("yaw", 0.0)) for b in self.sc["fixtures"]]; self.edge_y = float(P311.EDGE_Y); rng = self.rng; self.roots = []; self.root_id = None; self.visits = {}; self.degree = {}; self.macro = {}; self.macro_fams = {}; self.fam_done = {}; self.val_log = []; self.dec_logs = []; self.nodes_seen = set(); self.node_new_entries = set(); self.last_children = []
        self.RG = P5.RootGen5(self.env, u, u.obj, self.entry, self.bx, self.T_GT, rng, pose_i=self.sysd["start_pose_index"]); self.RGc = ORIG_ROOTGEN311(self.env, u, u.obj, self.entry, self.bx, self.T_GT, rng)
        f = self.run / "index.json"; self.index = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=self.spec, args=dict(arm=self.arm, seed=self.seed, ticks=self.budget, k=k, families=list(self.fams), dedup=self.dedup), tool=a.tool, grasp_id=self.grasp["id"], T_GT=self.grasp["T_GT"], catalog_sha=P38.CAT["sha256"], attachment="rigid_v2_inertia_floor_1e-3", play_version="51", arm=self.arm, play51=PLAY51_SHA, play5=P5.PLAY5_SHA, play41=P41.PLAY41_SHA, play311=P311.PLAY311_SHA, exec311=EXEC311_SHA, roots_sha=P311.ROOTS38_SHA, assets5=P5.ASSETS.get("created"), assets5_sha=hashlib.sha256(Path("docs/cross_effector_wm_5/ASSETS_5.json").read_bytes()).hexdigest()[:16], freeze=D.freeze_record(), cfg=CFG, mix=MIX.get(self.arm), scene=dict(edge_y=self.edge_y, step=P5.ASSETS["step"], physics=P5.ASSETS["physics"], start_pose_index=self.sysd["start_pose_index"], jitter=P5.JITTER, xy0=P5.XY0)), episodes=[], scenes=[], ticks=0, status="RUNNING")
        geom = None; m = None
        if self.reg.n["state"] > 0:
            self.resume()
        if self.charged >= self.budget:
            print("[play51] budget already reached", flush=True); return
        try:
            cur = None
            while self.charged < self.budget:
                if disk_free_gb(self.run) < CFG["min_disk_gb"]:
                    print(f"[play51 {self.arm}] DISK STOP at {self.charged} ticks", flush=True); self.index["status"] = "DISK_STOP"; break
                # verification queue (Ours51 only; bounded share of the budget)
                if self.vq and self.vq[0]["expect"] > CFG["verify_budget_frac"] * self.budget - self.charged_verify:
                    self.vq.popleft(); continue                                                        # R1 (cap enforced on the expected cost of the repeat)
                if self.vq and self.charged_verify < CFG["verify_budget_frac"] * self.budget and rng.random() < 0.5:
                    item = self.vq[0]; e = item["entry"]; ok, m = self.restore_entry(e, "verification", dict(of=item["of"], why=item["why"]))
                    if ok:
                        if geom is None:
                            geom = P311.PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
                        saved = u.get_state_dict(); self.execute(e, m, geom, item["u"], item["key"], item["vec"], saved, "verification", verify_of=item["of"]); item["repeats"] -= 1
                    if not ok or item["repeats"] <= 0:
                        self.vq.popleft()
                    continue
                e, bucket, scores, cfam = self.select_source(rng); self.bucket_counts[bucket] += 1
                if e is None:
                    e, m = self.new_root(cfam or "ordinary")
                    if e is None:
                        continue
                    self.reg.append("reset", dict(reset_id=self.reg.next_id("reset"), selected_state_id=e["state_id"], selection_bucket=bucket, selection_score=scores, constructed_family=cfam, restore_ok=True, cost_ticks=0, tick=self.charged))
                else:
                    ok, m = self.restore_entry(e, bucket, scores)
                    if not ok:
                        e["invalid"] += 0; continue
                if geom is None:
                    geom = P311.PhysicalToolGeometry(a.tool, u.tool_info, m["T_GT"], working=(0.0, 0.3))
                saved = u.get_state_dict(); K = CFG["k_matched"] if self.arm == "M51" else k; props = self.propose_set(m, geom, rng, bucket, e, K)
                if not props:
                    self.last_children = []; continue
                self.decisions += 1; children = []
                for u_, status, key, vec in props:
                    if key is None:
                        key, vec = D.action_signature(u_, e["node51"], None, VERSIONS.get(u_["family"], PRIMS38_SHA))
                    trec, ent = self.execute(e, m, geom, u_, key, vec, saved, bucket)
                    if ent is not None:
                        children.append(ent)
                    if self.charged >= self.budget:
                        break
                self.last_children = children
                if len(self.shard["recs"]) >= 12:
                    self.flush_shard()
                if self.decisions % 5 == 0:
                    self.save_index(); print(f"[play51 {self.arm} s{self.seed}] dec {self.decisions} charged {self.charged}/{self.budget} (verify {self.charged_verify}) states {len(self.states)} tr {len(self.transitions)} arch {len(self.arch)} cells {self.den.summary()['res1']['cells']} buckets {dict(self.bucket_counts)} wall {time.time() - self.t0:.0f}s", flush=True)
            self.flush_shard(final=self.charged >= self.budget)
        finally:
            self.flush_shard(final=self.charged >= self.budget); self.save_index(final=self.charged >= self.budget); self.env.close()   # status fix 19:40 (metadata only; flush_shard skipped save_index on an empty shard)
        print(f"[play51 {self.arm} s{self.seed}] done charged {self.charged} states {len(self.states)} transitions {len(self.transitions)} wall {time.time() - self.t0:.0f}s", flush=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=ARMS); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ticks", type=int, default=2000); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=CFG["k"]); ap.add_argument("--families", default=",".join(FAMS_LIB)); x = ap.parse_args()
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=x.seed, pool=30, k=x.k, decisions=10 ** 6, settle=14, scene_limit=10 ** 9, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = Collector51(ns, split, grasp, x.arm, x.out, x.seed, x.ticks, [f for f in x.families.split(",") if f], dedup=(x.arm != "Ours51-noDedup")); C.run_all(x.k)


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    main()
