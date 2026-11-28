"""Phase 5.3 collectors (PLAN_53.md): efficient contact-transition coverage on the fixed box system with the Phase 5.2 layout, built on the
Phase 5.2 collector (play52.Collector52: executor, registry, annotations, signatures, novelty cache, verification queue).
  V1 'RandPivot'       uniform play (1 - route_share) + pivot routes (route_share) from uniformly chosen stable archived states; the pivot family
                       follows the source geometry (step pivot when seated at the step, edge flip when overhanging, else table pivot; with
                       probability p_prep a transport toward the step / edge instead); no coverage machinery, no constructed sources.
  V2 'TransTarget'     V1 + transition targeting: the (source face -> adjacent target face) pair with the fewest CONTACT face changes so far is
                       chosen (weights 1 / (1 + count)); the source is drawn among stable archived states on that face with weight 1 / sqrt(1 +
                       visits) (Go-Explore); the pivot direction is the body-frame outward normal of the target face (the box tips onto the face
                       it is pushed toward): proposals of the pivot family are resampled until the push direction is within 45 deg of it.
  V3 'TransTarget+Cells' V2 + the non-route share drawn from a Go-Explore / KPIECE cell archive (cell = support face x 30 deg orientation bin x
                       proximity class; weight 1 / sqrt(1 + selections) x (1 + exterior bonus for faces without an observed outgoing contact
                       transition)) + stable-verified constructed sources (near_step / seated / edge_near / edge_over; accepted only when the
                       descriptor says stable at rest) for <= construct_cap of the route ticks.
  V4 'StagedFix'       Ours52 with constructed families restricted to the stable ones and route share 0.5 (minimal fix of 5.2).
Variants are registered in results/phase_5_3/registry/variants53.json by play53 (CFG53 dump) before the development runs.
  P39_CTX=p53 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \\
    python scripts/v53/play53.py --arm V2 --seed 0 --ticks 10000 --out results/phase_5_3/runs/dev/V2_s0"""
import argparse, hashlib, json, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v53"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import play52 as P52
P51 = P52.P51; P5 = P52.P5; P311 = P52.P311; P38 = P52.P38; D = P52.D; CFG52 = P52.CFG52
from opportunistic_play.common import wxyz_to_R

PLAY53_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
BASE = dict(route_share=0.5, bootstrap_frac=0.1, p_prep=0.3, p_construct_route=0.0, construct_cap=0.25, construct_families=("near_step", "seated", "edge_near", "edge_over"), targeting=False, cells=False, k_route=3, k_stage1=2, align_cos=0.7071, exterior_bonus=0.5, uniform_root_p=0.15)
VARIANTS = {
    "V1": dict(BASE),
    "V2": dict(BASE, targeting=True),
    "V3": dict(BASE, targeting=True, cells=True, p_construct_route=0.25),
    "V2r33": dict(BASE, targeting=True, route_share=0.34),
    "V3r33": dict(BASE, targeting=True, cells=True, p_construct_route=0.25, route_share=0.34),
    "V4": dict(BASE, staged=True, route_share=0.5, p_construct_route=0.4, construct_cap=0.4),
    "V5": dict(BASE, targeting=True, soft_align=True, route_mix=dict(eflip5=0.5, tpivot=0.3, fixture=0.2), chain_after_handoff=True, p_prep=0.0),
    "V6": dict(BASE, targeting=True, soft_align=True, route_mix=dict(eflip5=0.5, tpivot=0.3, fixture=0.2), chain_after_handoff=True, p_prep=0.0, cells=True),
    "V5r33": dict(BASE, targeting=True, soft_align=True, route_mix=dict(eflip5=0.5, tpivot=0.3, fixture=0.2), chain_after_handoff=True, p_prep=0.0, route_share=0.34),
    "V7": dict(BASE, targeting=False, soft_align=False, route_mix=dict(eflip5=0.6, tpivot=0.4, fixture=0.0), chain_after_handoff=False, p_prep=0.0),
    # round 3: yield bandit — Thompson sampling over (source face, pivot family) arms, reward = contact face change, score = p x novelty(face) / expected ticks
    "V8": dict(BASE, bandit=True, p_prep=0.0, route_share=0.5),
    "V8c": dict(BASE, bandit=True, p_prep=0.0, route_share=0.5, cells=True),
    "V8h": dict(BASE, bandit=True, p_prep=0.0, route_share=0.67),
    # round 4: knowledge-guided yield bandit — Beta priors from the pooled (face, family) yield table of the 5.2 / 5.3 development runs (5 pseudo-observations),
    # pair-level novelty (mean over adjacent target faces of 1 / (1 + contact transitions f->t)) with a floor, empty proposal sets count as failures
    "V9": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.3),
    "V9c": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.3, cells=True),
    "V9h": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.67, nov_floor=0.3),
    # round 5: V9c with the bandit arms actually executed (rounds 2-4 fell back to uniform proposals for bandit_ / chain_ buckets: bug fixed 00:20)
    "V10": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.3, cells=True),
    "V10u": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.3),
    # round 6: successor value (arms whose typical destination is a cheap-pivot face score higher) + stronger pair-level novelty decay
    "V11": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.05),
    "V11c": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.05, cells=True),
    # round 7 (01:30): the end-face audit showed 60-89 % of the 5.3 collectors' contact face changes are knock-overs of the box standing on its end;
    # V12 restricts the bandit's SOURCE faces to lying faces (±c1, ±c2) so that the budget goes to lying-to-lying transitions (the reorientation-relevant ones)
    "V12": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.0, lying_only=True),
    "V12c": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.0, lying_only=True, cells=True),
    # round 8 (02:35): parameter diagnostic (RESULTS_53 §P) — step pivots from lying faces complete 22 % with a planned moment arm of 8-12 cm and 16 % at 16-20 cm
    # vs 1 % above 20 cm; table pivots complete only when the box is against the step (gap < 5 mm: 7 % vs 0 % far away). V13 = V12c + moment-arm filter for
    # pivot proposals (resample until the planned moment arm is in [0.08, 0.12) or [0.16, 0.20) m) + table pivots only when the step gap is < 2 cm.
    "V13": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.0, lying_only=True, cells=True, moment_bins=((0.08, 0.12), (0.16, 0.20)), tpivot_gap_max=0.02),
    "V13u": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.0, lying_only=True, moment_bins=((0.08, 0.12), (0.16, 0.20)), tpivot_gap_max=0.02),
    # round 9 (03:47): V14 = V13 with the bandit reward restricted to lying-to-lying face changes (a flip that lands the box on an end face counts as a failure)
    "V14": dict(BASE, bandit=True, prior=True, p_prep=0.0, route_share=0.5, nov_floor=0.05, nov_pow=2.0, succ_w=0.0, lying_only=True, cells=True, moment_bins=((0.08, 0.12), (0.16, 0.20)), tpivot_gap_max=0.02, reward_lying=True),
}
BANDIT_FAMS = ("tpivot", "eflip5", "hpivot"); BANDIT_COST = dict(tpivot=45.0, eflip5=180.0, hpivot=47.0)
PRIOR_YIELD = {("+c0", "tpivot"): 0.91, ("-c0", "tpivot"): 0.93, ("+c0", "eflip5"): 0.56, ("+c2", "eflip5"): 0.42, ("+c2", "hpivot"): 0.13, ("+c2", "tpivot"): 0.05, ("+c1", "eflip5"): 0.13, ("-c2", "eflip5"): 0.11, ("-c1", "eflip5"): 0.09, ("-c2", "hpivot"): 0.07, ("-c1", "hpivot"): 0.05, ("+c1", "tpivot"): 0.04, ("+c1", "hpivot"): 0.04, ("-c2", "tpivot"): 0.03, ("-c1", "tpivot"): 0.01}
PRIOR_N = 5.0
PRIOR_DST = {("+c0", "tpivot"): ("+c1", "-c1", "-c2"), ("-c0", "tpivot"): ("-c2", "+c1", "-c1"), ("+c0", "eflip5"): ("-c2", "-c1", "+c2"), ("+c2", "eflip5"): ("+c0", "+c1", "-c1"), ("+c2", "hpivot"): ("+c1",), ("+c2", "tpivot"): ("+c1",), ("+c1", "eflip5"): ("-c0", "-c2", "+c0"), ("-c2", "eflip5"): ("-c0", "-c1"), ("-c1", "eflip5"): ("-c2", "-c0")}


def face_value(face):
    """Best prior yield per 1k ticks of any pivot family from a face (the value of arriving there)."""
    return max([PRIOR_YIELD.get((face, fam), 0.02) / BANDIT_COST[fam] * 1000.0 for fam in BANDIT_FAMS])
FACES = tuple(f"{s}c{k}" for k in range(3) for s in ("+", "-"))


def adjacent(face):
    k = int(face[2]); return [f"{s}c{j}" for j in range(3) if j != k for s in ("+", "-")]


def normal(face):
    v = np.zeros(3); v[int(face[2])] = 1.0 if face[0] == "+" else -1.0; return v


class Collector53(P52.Collector52):
    def __init__(self, ns, split, grasp, arm, out, seed, budget, fams, dedup=True):
        self.cfg = dict(VARIANTS[arm]); self.arm53 = arm
        if self.cfg.get("staged"):
            CFG52["mix"] = dict(uniform=0.25, coverage=0.25, routes=0.5); CFG52["construct_families"] = dict(table=("balanced",), fixture=("near_step", "seated"), edge=("edge_near", "edge_over")); CFG52["p_construct_route"] = 0.4
        super().__init__(ns, split, grasp, "Ours52", out, seed, budget, fams, dedup=dedup); self.arm52 = "Ours52"
        self.tcount = defaultdict(int); self.visits53 = defaultdict(int); self.cell_sel = defaultdict(int); self.route_ticks53 = dict(reached=0.0, constructed=0.0); self.stats53 = defaultdict(int); self.cur_target = None; self.last_handoff = None; self.cur_fam = None; self.bandit = defaultdict(lambda: [0, 0]); self.n_out = defaultdict(int); self.cur_arm = None

    # ------------------------------------------------------------------ bookkeeping helpers
    def stable_entries(self):
        return [e for e in self.ok_entries() if e["d"].get("stable") and e["d"].get("support") in FACES]

    def route_of(self, d):
        if d.get("step_gap") is not None and d["step_gap"] < CFG52["fixture_gap_bins"][0]:
            return "fixture"
        if (d.get("overhang") or 0.0) > 0.0 or (d.get("edge_margin") is not None and d["edge_margin"] < 0.02):
            return "edge"
        return "table"

    def cell_of(self, d):
        rv = np.asarray(d["rotvec_red"], float); ob = tuple(np.floor(rv / np.radians(30.0)).astype(int).tolist()); prox = "step" if (d.get("step_gap") is not None and d["step_gap"] < 0.03) else ("edge" if (d.get("edge_margin") is not None and d["edge_margin"] < 0.03) else "free"); return (d.get("support"), ob, prox)

    # ------------------------------------------------------------------ source selection
    def select_source(self, rng):
        if self.cfg.get("staged"):
            return super().select_source(rng)
        c = self.cfg; ok = self.ok_entries(); self.cur_target = None
        if self.charged < c["bootstrap_frac"] * self.budget or not ok:
            self.arm = "U51"; out = P51.Collector51.select_source(self, rng); self.arm = "Ours51"; return out[0], "bootstrap_" + out[1], out[2], out[3]
        if rng.random() >= c["route_share"]:                                                              # exploration share
            if c["cells"]:
                ent = ok; cells = defaultdict(list)
                for e in ent:
                    cells[self.cell_of(e["d"])].append(e)
                keys = list(cells); faces_out = {f for (f, _t) in self.tcount if self.tcount[(f, _t)] > 0}
                w = np.array([(1.0 / np.sqrt(1.0 + self.cell_sel[k])) * (1.0 + c["exterior_bonus"] * float(k[0] not in faces_out)) for k in keys]); w /= w.sum(); k = keys[int(rng.choice(len(keys), p=w))]; self.cell_sel[k] += 1; e = cells[k][int(rng.integers(len(cells[k])))]
                return e, "cell", dict(cell=[str(x) for x in k], n_sel=int(self.cell_sel[k])), None
            if rng.random() < c["uniform_root_p"]:
                return None, "uniform_root", {}, None
            return ok[int(rng.integers(len(ok)))], "uniform_rand", {}, None
        # route share
        tot = self.route_ticks53["reached"] + self.route_ticks53["constructed"]
        if c["p_construct_route"] > 0 and (self.route_ticks53["constructed"] / max(tot, 1.0)) < c["construct_cap"] and rng.random() < c["p_construct_route"]:
            fams = list(c["construct_families"]); fam = fams[int(rng.integers(len(fams)))]; return None, "route_construct", dict(family=fam), fam
        st = self.stable_entries() or ok
        if c.get("chain_after_handoff") and self.last_handoff is not None:
            e = self.last_handoff; self.last_handoff = None
            if e["invalid"] < 2:
                self.visits53[e["state_id"]] += 1; return e, "chain_fixture", dict(chain="seat->hpivot"), None
        if c.get("bandit") and st:
            by_face = defaultdict(list)
            for e in st:
                by_face[e["d"].get("support")].append(e)
            arms = []
            for f, ents in by_face.items():
                if f not in FACES or (c.get("lying_only") and f in ("+c0", "-c0")):
                    continue
                seated = [e for e in ents if P52.Collector52.pre_pivot_ok(self, "fixture", e["d"])]
                for fam in BANDIT_FAMS:
                    pool = seated if fam == "hpivot" else ents
                    if fam == "tpivot" and c.get("tpivot_gap_max") is not None:
                        pool = [e for e in ents if e["d"].get("step_gap") is not None and e["d"]["step_gap"] < c["tpivot_gap_max"]]
                    if pool:
                        a_, b_ = self.bandit[(f, fam)]; y0 = PRIOR_YIELD.get((f, fam), 0.1) if c.get("prior") else None
                        p_ = rng.beta(1.0 + a_ + (PRIOR_N * y0 if y0 is not None else 0.0), 1.0 + b_ + (PRIOR_N * (1 - y0) if y0 is not None else 0.0))
                        nov = (max(c.get("nov_floor", 0.0), float(np.mean([1.0 / (1.0 + self.tcount[(f, t)]) ** c.get("nov_pow", 1.0) for t in adjacent(f)]))) if c.get("prior") else 1.0 / (1.0 + self.n_out[f]))
                        succ = c.get("succ_w", 0.0) * float(np.mean([face_value(t) for t in PRIOR_DST.get((f, fam), adjacent(f))])) if c.get("succ_w") else 0.0
                        arms.append((p_ * (nov + succ) / BANDIT_COST[fam] * 1000.0, f, fam, pool))
            if arms:
                sc, f, fam, pool = max(arms, key=lambda x: x[0]); wv = np.array([1.0 / np.sqrt(1.0 + self.visits53[e["state_id"]]) for e in pool]); wv /= wv.sum(); e = pool[int(rng.choice(len(pool), p=wv))]; self.visits53[e["state_id"]] += 1; self.cur_fam = fam; self.cur_arm = (f, fam); self.cur_target = None
                return e, "bandit_" + self.bucket_route(e["d"]), dict(src_face=f, fam=fam, score=float(sc), succ=int(self.bandit[(f, fam)][0]), fail=int(self.bandit[(f, fam)][1])), None
        if c.get("route_mix"):
            fams = list(c["route_mix"]); w = np.array([c["route_mix"][f] for f in fams]); w /= w.sum(); pick = fams[int(rng.choice(len(fams), p=w))]; self.cur_fam = pick
        else:
            self.cur_fam = None
        if c["targeting"] and st:
            by_face = defaultdict(list)
            for e in st:
                by_face[e["d"].get("support")].append(e)
            pairs = [(f, t) for f in by_face if f in FACES for t in adjacent(f)]
            if pairs:
                w = np.array([1.0 / (1.0 + self.tcount[p]) for p in pairs]); w /= w.sum(); f, t = pairs[int(rng.choice(len(pairs), p=w))]; cand = by_face[f]
                wv = np.array([1.0 / np.sqrt(1.0 + self.visits53[e["state_id"]]) for e in cand]); wv /= wv.sum(); e = cand[int(rng.choice(len(cand), p=wv))]; self.visits53[e["state_id"]] += 1; self.cur_target = t
                return e, "target_" + self.bucket_route(e["d"]), dict(src_face=f, target_face=t, count=int(self.tcount[(f, t)]), fam=self.cur_fam), None
        e = st[int(rng.integers(len(st)))]; self.visits53[e["state_id"]] += 1; return e, "route_" + self.bucket_route(e["d"]), dict(src_face=e["d"].get("support"), fam=self.cur_fam), None

    def moment_arm_of(self, m, u):
        """Planned moment arm of a pivot proposal (as play52.execute computes it, before execution)."""
        try:
            Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); dv = Rc.apply(np.asarray(u["d"], float)); dv = np.array([dv[0], dv[1], 0.0]); q_w, u_w, _ = P52.pivot_geometry(self.obj, Rc, p, dv / max(np.linalg.norm(dv), 1e-9), self.bx if u["family"] == "hpivot" else None); s_w = Rc.apply(np.asarray(u["s"], float)) + p; return float(np.linalg.norm(np.cross(s_w - q_w, u_w)))
        except Exception:
            return None

    def bucket_route(self, d):
        """Route of the next proposal: the drawn route family (eflip5 -> edge, tpivot -> table, fixture -> fixture) or the geometry rule."""
        f = getattr(self, "cur_fam", None)
        if f == "eflip5":
            return "edge"
        if f == "tpivot":
            return "table"
        if f in ("fixture", "hpivot"):
            return "fixture"
        return self.route_of(d)

    # ------------------------------------------------------------------ proposals
    def propose_set(self, m, geom, rng, bucket, e, K):
        if self.cfg.get("staged"):
            return super().propose_set(m, geom, rng, bucket, e, K)
        if not (bucket.startswith("route_") or bucket.startswith("target_") or bucket.startswith("bandit_") or bucket.startswith("chain_")):
            self.arm = "U51"; out = P51.Collector51.propose_set(self, m, geom, rng, "rand", e, K); self.arm = "Ours51"; return [(u, s, k, v) for u, s, k, v in out]
        route = bucket.split("_", 1)[1]; d = e["d"]; c = self.cfg
        if route == "construct":
            route = self.route_of(d)
        pre = P52.Collector52.pre_pivot_ok(self, route, d); cf = getattr(self, "cur_fam", None)
        if bucket == "chain_fixture":
            route = "fixture"; pre = P52.Collector52.pre_pivot_ok(self, "fixture", d); prep = not pre; fam = "hpivot" if pre else "seat"
        elif bucket.startswith("bandit_"):
            fam = cf; prep = False; route = self.bucket_route(d)
        elif c.get("route_mix") and cf == "eflip5":
            fam = "eflip5"; prep = False                                                                   # the edge flip is executed directly from any stable state (it transports and flips)
        elif c.get("route_mix") and cf == "tpivot":
            fam = "tpivot"; prep = False
        elif c.get("route_mix") and cf == "fixture":
            prep = not pre; fam = "hpivot" if pre else "seat"
        else:
            prep = (route != "table" and not pre); fam = (CFG52["stage_families"][route][0] if prep else CFG52["stage_families"][route][-1])
            if route == "table" and rng.random() < c["p_prep"]:                                        # occasional preparation toward the step / edge so that fixture / edge pivots become reachable
                r2 = "fixture" if rng.random() < 0.5 else "edge"; fam = CFG52["stage_families"][r2][0]; route = r2; prep = True
        stage = 1 if prep else (2 if route != "table" else 1); n_t = normal(self.cur_target) if (self.cur_target and not prep and fam in ("tpivot", "hpivot")) else None
        src_cell = e["node51"]; props = []; chosen = []; tries = 0; K2 = c["k_route"] if not prep else c["k_stage1"]; best = None; self._g_body = wxyz_to_R(m["q"]).inv().apply(np.array([0.0, 0.0, 1.0]))
        while len(props) < K2 and tries < 16 * K2:
            tries += 1; us = self.one(fam, m, geom, self.obj, self.bx, rng)
            if not us:
                continue
            u = dict(us[0], route=route, stage=stage, target_face=self.cur_target)
            if c.get("moment_bins") and bucket.startswith("bandit_") and fam in ("tpivot", "hpivot") and tries <= 12 * K2:
                ma = self.moment_arm_of(m, u)
                if ma is None or not any(lo <= ma < hi for lo, hi in c["moment_bins"]):
                    self.stats53["moment_filtered"] += 1; continue
            if n_t is not None and "d" in u:
                cos = float(np.dot(np.asarray(u["d"], float) / max(np.linalg.norm(u["d"]), 1e-9), n_t))
                if best is None or cos > best[0]:
                    best = (cos, u)
                if cos < c["align_cos"] and not c.get("soft_align"):
                    continue
                if c.get("soft_align") and tries <= 4 and cos < c["align_cos"]:                          # soft: first four samples must align, afterwards any sample is accepted
                    continue
            key, vec = self.sig52(u, src_cell, d); ck = f"{src_cell}|{u['family']}"; prior = self.cache["vecs"].get(ck, []); dmin = float(min([np.linalg.norm(vec - v) for v in prior] + [np.inf])); status = "accepted"
            if self.dedup and (key in {x[0] for x in chosen} or self.cache["keys"].get(key, 0) > 0 or dmin < D.FREEZE["novelty_threshold"] or any(np.linalg.norm(vec - v) < D.FREEZE["novelty_threshold"] for _k, v, _u in chosen)):
                status = "skipped_as_duplicate"
            self.reg.append("proposal", dict(proposal_id=self.reg.next_id("proposal"), source_state_id=e["state_id"], source_cell=src_cell, bucket=bucket, route=route, stage=stage, family=u["family"], signature=key, status=status, nearest_prior_distance=(None if not np.isfinite(dmin) else round(dmin, 3)), tick=self.charged))
            if status == "accepted":
                props.append((u, status, key, vec)); chosen.append((key, vec, u))
        if not props and best is not None:                                                             # no aligned, novel proposal: take the best-aligned one
            u = best[1]; key, vec = self.sig52(u, src_cell, d); props.append((u, "accepted", key, vec)); self.stats53["fallback_best_aligned"] += 1
        if not props and bucket.startswith("bandit_") and self.cur_arm is not None:
            self.bandit[self.cur_arm][1] += 1; self.stats53["bandit_empty"] += 1
        self.stats53[f"props_{route}_{'prep' if prep else 'pivot'}"] += len(props); return props

    # ------------------------------------------------------------------ execution bookkeeping: contact face-change counts per (face, face)
    def execute(self, e, m, geom, u, key, vec, saved, bucket, verify_of=None):
        trec, ent = super().execute(e, m, geom, u, key, vec, saved, bucket, verify_of=verify_of)
        if trec is None:
            return trec, ent
        route = u.get("route"); self.last_handoff = None
        if ent is not None and u.get("family") in ("seat", "to_edge") and str(trec["termination_reason"]).startswith("handoff"):
            self.last_handoff = ent
        if route:
            self.route_ticks53["constructed" if self.states[e["state_id"]]["origin"] == "constructed_reset" else "reached"] += int(trec["duration_ticks"])
        d_src = e["d"]; d_dst = self.states[trec["destination_state_id"]]["phi_raw"]; ok_fc = bool(trec.get("face_change") and trec.get("stable_after_release") and trec.get("contact_established") and d_dst.get("stable") and d_src.get("support") in FACES and d_dst.get("support") in FACES)
        if bucket.startswith("bandit_") and u.get("family") in BANDIT_FAMS and d_src.get("support") in FACES:
            rew = ok_fc and (not self.cfg.get("reward_lying") or d_dst.get("support") not in ("+c0", "-c0")); arm = (d_src["support"], u["family"]); self.bandit[arm][0 if rew else 1] += 1; self.stats53["bandit_pulls"] += 1
        if ok_fc:
            self.n_out[d_src["support"]] += 1; self.tcount[(d_src["support"], d_dst["support"])] += 1; self.stats53["contact_face_changes"] += 1
            if u.get("target_face") and d_dst["support"] == u["target_face"]:
                self.stats53["target_hits"] += 1
        return trec, ent

    def new_root(self, family="ordinary"):
        """Constructed sources (non-staged variants) count only when the descriptor says stable at rest; otherwise the root is rejected (charged)."""
        if self.cfg.get("staged") or family == "ordinary" or family not in self.cfg["construct_families"]:
            return super().new_root(family)
        for _ in range(3):
            e, m = super().new_root(family)
            if e is None:
                return None, None
            if e["d"].get("stable"):
                return e, m
            self.stats53["constructed_rejected_unstable"] += 1; e["invalid"] = 2                        # never reused as a source
        return None, None

    def save_index(self, final=False):
        self.index["arm53"] = self.arm53; self.index["cfg53"] = self.cfg; self.index["play53"] = PLAY53_SHA; self.index["stats53"] = dict(self.stats53); self.index["tcount"] = {f"{a}->{b}": n for (a, b), n in self.tcount.items()}; self.index["route_ticks53"] = self.route_ticks53; self.index["bandit"] = {f"{k[0]}|{k[1]}": v for k, v in self.bandit.items()}; super().save_index(final)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=sorted(VARIANTS)); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ticks", type=int, default=10000); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=4); x = ap.parse_args()
    reg = Path("results/phase_5_3/registry/variants53.json"); reg.parent.mkdir(parents=True, exist_ok=True)
    if not reg.exists():
        reg.write_text(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M"), play53=PLAY53_SHA, play52=hashlib.sha256(Path("scripts/v52/play52.py").read_bytes()).hexdigest()[:16], variants=VARIANTS, faces=FACES), indent=1))
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=x.seed, pool=30, k=x.k, decisions=10 ** 6, settle=14, scene_limit=10 ** 9, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = Collector53(ns, split, grasp, x.arm, x.out, x.seed, x.ticks, P51.FAMS_LIB, dedup=True); P51.CFG["min_disk_gb"] = 1.25
    _scene5 = C.scene5
    def scene_with_phys(i):
        sc = _scene5(i); sc["phys"] = C.phys5; sc["collision"] = "decomp"; sc["tool_collision"] = P311.S.CFG["scene"]["tool_collision"]; return sc
    C.scene5 = scene_with_phys; C.run_all(x.k)


if __name__ == "__main__":
    main()
