"""Phase 5.2 collectors on the fixed box system with the interior fixture layout (CLAUDE_INSTRUCTIONS_52 §6–7). Built on the Phase 5.1
collector (scripts/v51/play51.Collector51: one environment per run, archive, registry, novelty cache, verification queue, resume) with:
  layout   scene52.install(): the registered Phase 5.2 fixture pose (step on the interior +x side, long axis along y)
  arms     U52 (= 5.1 uniform), G3R52 (= 5.1 new-node-first continuation), Cov51R52 (= 5.1 coverage-only with its frozen repairs),
           Ours52 (stage A: uniform for the first 20 % of the budget; stage B: uniform 0.15 / generic coverage 0.15 / route coverage 0.70 with
           adaptive table / fixture / edge-pivot weights), Ours52-noNovelty (cache disabled)
  routes   table pivot = tpivot (+ matched inward poke control); fixture pivot = seat (transport until fixture contact) -> hpivot; edge pivot =
           to_edge (transport to a safe overhang) -> eflip5; chains executed stage by stage from a reached source (every stage is its own
           logged transition) or from a constructed pre-pivot source (<= 40 % of route ticks; never root-reachable)
  records  transitions carry route / stage / source class, pivot-axis class, moment-arm estimate, measured impulse, effective flag, contact /
           pivot / face-change / stable flags; adaptive weight updates in registry/adapt.jsonl; signature = desc51 signature + route / stage /
           axis / gap-overhang fields
  P39_CTX=p52 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \\
    python scripts/v52/play52.py --arm Ours52 --seed 0 --ticks 40000 --out results/phase_5_2/runs/confirm/Ours52_s0"""
import argparse, hashlib, json, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import scene52 as S52
LAYOUT = S52.install()
import play51 as P51
P5 = P51.P5; P311 = P51.P311; P38 = P51.P38
from opportunistic_play.common import wxyz_to_R
from opportunistic_play.contacts.extract import PAIR_IDX as PI, aggregate_pairs
from opportunistic_play.envs.robot_controller import DT
from opportunistic_play.phase311.exec311 import VERSIONS
from opportunistic_play.phase38.prims38 import PRIMS38_SHA, pivot_geometry
from opportunistic_play.phase51 import desc51 as D

PLAY52_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
ARMS = ("U52", "G3R52", "Cov51R52", "Ours52", "Ours52-noNovelty"); BASE = dict(U52="U51", G3R52="G0c51", Cov51R52="Cov51", Ours52="Ours51", **{"Ours52-noNovelty": "Ours51"})
CFG52 = dict(bootstrap_frac=0.20, mix=dict(uniform=0.15, coverage=0.15, route=0.70), routes=("table", "fixture", "edge"), route_bounds=(0.15, 0.50), adapt_window=2000, p_construct_route=0.40, construct_cap=0.40,
             construct_families=dict(table=("partial", "balanced"), fixture=("near_step", "seated"), edge=("edge_near", "edge_over")), coverage_construct_families=("face", "near_step", "edge_near"),
             stage_families=dict(table=("tpivot",), fixture=("seat", "hpivot"), edge=("to_edge", "eflip5")), k_route=3, k_stage1=2, control_family="poke",
             effective=dict(translation_m=0.01, rotation_deg=5.0, impulse_Ns=0.05), fixture_gap_bins=(0.01, 0.04), overhang_bins=(0.05, 0.2), pivot_min_deg=5.0,
             adapt_stable_only=True, adapt_complete_weight=4.0)
P51.CFG["verify_budget_frac"] = 0.05; P51.CFG["verify_max_repeats"] = 1


def axis_class(u, d):
    """Pivot-axis class of a proposal: family + sign of the moment direction about the body axis most aligned with the pivot axis."""
    fam = u.get("family"); dv = np.asarray(u.get("d", [0, 0, 0]), float)
    if fam in ("tpivot", "hpivot"):
        ax = np.cross([0, 0, 1.0], dv); ax = ax / max(np.linalg.norm(ax), 1e-9); k = int(np.argmax(np.abs(ax))); return f"{fam}:{'+' if ax[k] >= 0 else '-'}b{k}"
    if fam == "yawarc":
        return f"yaw:{'+' if u.get('yaw_sign', 1.0) >= 0 else '-'}z"
    if fam == "eflip5":
        return "edge:x"
    return "none"


class Collector52(P51.Collector51):
    def __init__(self, a, split, grasp, arm, run_dir, seed, budget, families, dedup=True):
        super().__init__(a, split, grasp, BASE[arm], run_dir, seed, budget, families, dedup=dedup); self.arm52 = arm; self.reg.run_id = f"{arm}s{seed}"; self.route_w = {r: 1.0 / 3 for r in CFG52["routes"]}; self.route_stats = {r: defaultdict(int) for r in CFG52["routes"]}; self.route_ticks = {r: dict(reached=0, constructed=0) for r in CFG52["routes"]}
        self.reg.n["annotation"] = self.reg.count("annotation"); self.adapt_file = self.run / "registry" / "adapt.jsonl"; self.last_adapt = 0; self.window = {r: defaultdict(float) for r in CFG52["routes"]}; self.orient_cells = set(); self.mode_cells = set(); self.chain_state = None
        if self.adapt_file.exists():
            for line in self.adapt_file.read_text().splitlines():
                if line.strip().endswith("}"):
                    rec = json.loads(line); self.route_w = rec["weights_after"]; self.last_adapt = rec["tick"]

    # ------------------------------------------------------------------ Ours52 source selection
    def select_source(self, rng):
        if self.arm52 not in ("Ours52", "Ours52-noNovelty"):
            return super().select_source(rng)
        if self.charged < CFG52["bootstrap_frac"] * self.budget:                                          # stage A: matched uniform bootstrap
            self.arm = "U51"; out = super().select_source(rng); self.arm = "Ours51"; return out[0], "bootstrap_" + out[1], out[2], out[3]
        if self.charged - self.last_adapt >= CFG52["adapt_window"]:
            self.adapt_weights()
        r = rng.random(); ok = self.ok_entries()
        if r < CFG52["mix"]["uniform"] or not ok:
            self.arm = "U51"; out = super().select_source(rng); self.arm = "Ours51"; return out[0], "uniform_" + out[1], out[2], out[3]
        if r < CFG52["mix"]["uniform"] + CFG52["mix"]["coverage"]:
            if rng.random() < P51.CFG["p_construct"]:
                fams = list(CFG52["coverage_construct_families"]); return None, "coverage_construct", dict(family=fams[int(rng.integers(len(fams)))]), fams[int(rng.integers(len(fams)))]
            reach = self.reach_nodes(); S = np.array([self.den.cell_score(e["d"]) + (P51.CFG["reach_bonus"] if e["node51"] in reach else 0.0) for e in ok]); w = np.exp((S - S.max()) / 0.3); w /= w.sum(); i = int(rng.choice(len(ok), p=w)); return ok[i], "coverage", dict(score=float(S[i])), None
        route = str(rng.choice(CFG52["routes"], p=np.array([self.route_w[x] for x in CFG52["routes"]]))); self.cur_route = route; tot = self.route_ticks[route]["reached"] + self.route_ticks[route]["constructed"]
        allow_construct = (self.route_ticks[route]["constructed"] / max(tot, 1)) < CFG52["construct_cap"]
        if allow_construct and rng.random() < CFG52["p_construct_route"]:
            fams = CFG52["construct_families"][route]; fam = fams[int(rng.integers(len(fams)))]; return None, f"route_{route}_construct", dict(route=route, family=fam), fam
        # reached source: prefer entries already in the pre-pivot condition (stage 2), else any stable reached entry (stage 1)
        pre = [e for e in ok if self.pre_pivot_ok(route, e["d"])]; reach = self.reach_nodes(); cand = [e for e in (pre if pre and rng.random() < 0.6 else ok) if e["d"]["stable"]] or ok
        cand_r = [e for e in cand if e["node51"] in reach] or cand; e = cand_r[int(rng.integers(len(cand_r)))]; return e, f"route_{route}", dict(route=route, pre_pivot=bool(self.pre_pivot_ok(route, e["d"]))), None

    def pre_pivot_ok(self, route, d):
        if route == "table":
            return True
        if route == "fixture":
            return d.get("step_gap") is not None and d["step_gap"] < CFG52["fixture_gap_bins"][0]
        return (d.get("overhang") or 0.0) > 0.0 or (d.get("edge_margin") is not None and d["edge_margin"] < 0.02)

    def adapt_weights(self):
        """Bounded deficit-based update of the route weights (logged)."""
        scores = {}
        for r in CFG52["routes"]:
            w = self.window[r]; t = max(w["ticks"], 1.0); scores[r] = (w["new_orient"] + w["new_mode"]) / t * 1000 + CFG52["adapt_complete_weight"] * w["complete"] / t * 1000 - (w["entry_fail"] / max(w["attempts"], 1)) - 2 * (w["lost"] / max(w["attempts"], 1))
        v = np.array([scores[r] for r in CFG52["routes"]]); z = (v - v.mean()) / (v.std() + 1e-6); w = np.exp(z); w /= w.sum(); lo, hi = CFG52["route_bounds"]
        for _ in range(8):                                                                             # bounded simplex projection: every route in [lo, hi], weights sum to 1
            w = np.clip(w, lo, hi); w = w / w.sum()
        w = np.clip(w, lo, hi); w = w / w.sum()
        before = dict(self.route_w); self.route_w = {r: float(w[i]) for i, r in enumerate(CFG52["routes"])}
        with open(self.adapt_file, "a") as f:
            f.write(json.dumps(dict(tick=self.charged, window={r: dict(self.window[r]) for r in CFG52["routes"]}, scores=scores, weights_before=before, weights_after=self.route_w)) + "\n")
        self.window = {r: defaultdict(float) for r in CFG52["routes"]}; self.last_adapt = self.charged

    # ------------------------------------------------------------------ Ours52 proposals: route stages, matched controls, signature with route fields
    def propose_set(self, m, geom, rng, bucket, e, K):
        if not bucket.startswith("route_"):
            if bucket.startswith("bootstrap_") or bucket.startswith("uniform_"):
                self.arm = "U51"; out = P51.Collector51.propose_set(self, m, geom, rng, bucket.split("_", 1)[1], e, K); self.arm = "Ours51"; return [(u, s, k, v) for u, s, k, v in out]
            return super().propose_set(m, geom, rng, bucket, e, K)
        route = bucket.split("_")[1]; d = e["d"]; stage = 2 if (route != "table" and self.pre_pivot_ok(route, d)) else 1; fams = CFG52["stage_families"][route]; fam = fams[min(stage, len(fams)) - 1]
        src_cell = e["node51"]; props = []; tries = 0; chosen = []; self._g_body = wxyz_to_R(m["q"]).inv().apply(np.array([0.0, 0.0, 1.0])); K2 = CFG52["k_route"] if (route == "table" or stage == 2) else CFG52["k_stage1"]
        while len(props) < K2 and tries < 12 * K2:
            tries += 1; us = self.one(fam, m, geom, self.obj, self.bx, rng)
            if not us:
                continue
            u = dict(us[0], route=route, stage=stage); key, vec = self.sig52(u, src_cell, d); ck = f"{src_cell}|{u['family']}"; prior = self.cache["vecs"].get(ck, []); dmin = float(min([np.linalg.norm(vec - v) for v in prior] + [np.inf])); status = "accepted"
            if self.dedup and (key in {c[0] for c in chosen} or self.cache["keys"].get(key, 0) > 0 or dmin < D.FREEZE["novelty_threshold"] or any(np.linalg.norm(vec - v) < D.FREEZE["novelty_threshold"] for _k, v, _u in chosen)):
                status = "skipped_as_duplicate"
            if status == "accepted" and not self.batch_diverse(u, [c[2] for c in chosen]):
                status = "skipped_batch_diversity"
            self.reg.append("proposal", dict(proposal_id=self.reg.next_id("proposal"), source_state_id=e["state_id"], source_cell=src_cell, bucket=bucket, route=route, stage=stage, family=u["family"], signature=key, status=status, nearest_prior_distance=(None if not np.isfinite(dmin) else round(dmin, 3)), tick=self.charged))
            if status == "accepted":
                props.append((u, status, key, vec)); chosen.append((key, vec, u))
        if route == "table" and props:                                                                    # matched purely-inward control at the first proposal's patch
            base = props[0][0]; ctrl = dict(base, family=CFG52["control_family"], tag="control_inward", L=0.02, d=list(np.asarray(base["a"], float)), route=route, stage=stage, control=True); key, vec = self.sig52(ctrl, src_cell, d)
            if not (self.dedup and self.cache["keys"].get(key, 0) > 0):
                props.append((ctrl, "accepted", key, vec))
        return props

    def batch_diverse(self, u, prior):
        """A batch must differ in >= 2 of patch (20 mm), moment direction (d azimuth 45 deg), magnitude (delta / ms bins), duration (L / Phi bins), stage."""
        def f(x):
            s = np.floor(np.asarray(x.get("s", [0, 0, 0]), float) / 0.02).astype(int).tolist(); dv = np.asarray(x.get("d", [0, 0, 0]), float); az = int(np.floor((np.degrees(np.arctan2(dv[1], dv[0])) + 180) / 45)) if np.linalg.norm(dv[:2]) > 1e-6 else -1
            mag = (D._bin(float(x.get("delta", 0)), D.FREEZE["preload_bins_m"]), D._bin(float(x.get("ms", 0)), D.FREEZE["speed_classes"])); dur = (D._bin(float(x.get("L", 0) or 0), D.FREEZE["length_bins_m"]), D._bin(np.degrees(float(x.get("Phi", 0) or 0)), D.FREEZE["phi_bins_deg"])); return (tuple(s), az, mag, dur, x.get("stage"))
        a = f(u)
        for p in prior:
            b = f(p)
            if sum(int(a[i] != b[i]) for i in range(5)) < 2:
                return False
        return True

    def sig52(self, u, src_cell, d):
        key, vec = D.action_signature(u, src_cell, None, VERSIONS.get(u["family"], PRIMS38_SHA)); gap = d.get("step_gap"); oh = d.get("overhang") or 0.0
        extra = f"{u.get('route', 'none')}|s{u.get('stage', 0)}|{axis_class(u, d)}|g{D._bin(gap if gap is not None else 1.0, CFG52['fixture_gap_bins'])}|o{D._bin(oh, CFG52['overhang_bins'])}"
        return key + "|" + extra, vec                                                     # the continuous novelty vector stays 13-d (shared cache with the base proposers); gap / overhang are key fields

    # ------------------------------------------------------------------ execution with route bookkeeping (chains continue from the child)
    def execute(self, e, m, geom, u, key, vec, saved, bucket, verify_of=None):
        trec, ent = super().execute(e, m, geom, u, key, vec, saved, bucket, verify_of=verify_of); route = u.get("route"); stage = u.get("stage")
        if trec is None:
            if route:
                self.route_stats[route]["attempted"] += 1; self.route_stats[route]["entry_fail"] += 1; self.window[route]["attempts"] += 1; self.window[route]["entry_fail"] += 1
            return trec, ent
        # geometry / measurement annotations
        d_src = e["d"]; Rc = wxyz_to_R(m["q"]); p = np.asarray(m["p"], float); moment = None
        if u["family"] in ("tpivot", "hpivot") and "d" in u:
            try:
                dv = Rc.apply(np.asarray(u["d"], float)); dv = np.array([dv[0], dv[1], 0.0]); q_w, u_w, th_c = pivot_geometry(self.obj, Rc, p, dv / max(np.linalg.norm(dv), 1e-9), self.bx if u["family"] == "hpivot" else None); s_w = Rc.apply(np.asarray(u["s"], float)) + p; moment = float(np.linalg.norm(np.cross(s_w - q_w, u_w)))
            except Exception:
                moment = None
        tr = self.shard["trajs"][-1] if self.shard["trajs"] else None; impulse = float(np.sum(tr["agg_J"][:, PI["robot"]]) * DT) if tr is not None else 0.0; eff = trec["effect"]
        d_dst = self.states[trec["destination_state_id"]]["phi_raw"]; disp = float(np.linalg.norm(np.asarray(d_dst["p"][:2]) - np.asarray(d_src["p"][:2]))); rot = float(np.degrees(np.linalg.norm((wxyz_to_R(self.u.measure()["q"]) * Rc.inv()).as_rotvec())))
        ann = dict(route=route, stage=stage, control=bool(u.get("control")), source_class=("constructed" if self.states[e["state_id"]]["origin"] == "constructed_reset" else "reached"), axis_class=axis_class(u, d_src), moment_arm_m=moment, impulse_Ns=round(impulse, 4), translation_m=round(disp, 4), rotation_deg=round(rot, 2),
                   effective=bool(disp >= CFG52["effective"]["translation_m"] or rot >= CFG52["effective"]["rotation_deg"] or impulse >= CFG52["effective"]["impulse_Ns"]), contact_established=bool(eff.get("contact", 0) > 0), pivot_detected=bool(float(eff.get("tilt_peak", 0.0)) >= CFG52["pivot_min_deg"] or (route == "table" and float(eff.get("ang_settled", 0.0)) >= CFG52["pivot_min_deg"])),
                   stable_after_release=bool(eff.get("rest")), fixture_gap_src=d_src.get("step_gap"), overhang_src=d_src.get("overhang"))
        trec.update(ann); self.reg.append("annotation", dict(transition_id=trec["transition_id"], **ann, tick=self.charged))
        oc = self.orient_cell(d_dst); mc = (d_dst["support"], d_dst["tool_mode"], d_dst["table"], d_dst["fixture"], d_dst["tool"]); new_o = (oc not in self.orient_cells) and (bool(d_dst.get("stable")) or not CFG52["adapt_stable_only"]); new_m = mc not in self.mode_cells; self.orient_cells.add(oc); self.mode_cells.add(mc)
        if route:
            st = self.route_stats[route]; st["attempted"] += 1; st["entry_valid"] += 1; st["contact"] += int(ann["contact_established"]); st["pivot"] += int(ann["pivot_detected"]); st["face_change"] += int(bool(trec["face_change"])); st["stable"] += int(ann["stable_after_release"] and bool(trec["face_change"])); st["lost"] += int(bool(trec["object_lost"])); st["ticks"] += int(trec["duration_ticks"]); st[f"ticks_{ann['source_class']}"] += int(trec["duration_ticks"])
            self.route_ticks[route][ann["source_class"]] += int(trec["duration_ticks"]); w = self.window[route]; w["attempts"] += 1; w["ticks"] += trec["duration_ticks"]; w["new_orient"] += int(new_o); w["new_mode"] += int(new_m); w["lost"] += int(bool(trec["object_lost"])); w["complete"] += int(bool(trec["face_change"]) and ann["stable_after_release"])
        return trec, ent

    def orient_cell(self, d):
        rv = np.asarray(d["rotvec_red"], float); return tuple(np.floor(rv / np.radians(15.0)).astype(int).tolist())

    def save_index(self, final=False):
        self.index["routes52"] = {r: dict(self.route_stats[r]) for r in CFG52["routes"]}; self.index["route_weights"] = dict(self.route_w); self.index["route_ticks"] = self.route_ticks; self.index["arm52"] = self.arm52; self.index["layout52"] = LAYOUT["sha"]; self.index["play52"] = PLAY52_SHA; self.index["orient_cells"] = len(self.orient_cells); self.index["mode_cells"] = len(self.mode_cells); super().save_index(final)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=ARMS); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ticks", type=int, default=10000); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=4); x = ap.parse_args()
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=x.seed, pool=30, k=x.k, decisions=10 ** 6, settle=14, scene_limit=10 ** 9, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    C = Collector52(ns, split, grasp, x.arm, x.out, x.seed, x.ticks, P51.FAMS_LIB, dedup=(x.arm != "Ours52-noNovelty")); P51.CFG["min_disk_gb"] = 1.25
    _scene5 = C.scene5
    def scene_with_phys(i):
        sc = _scene5(i); sc["phys"] = C.phys5; sc["collision"] = "decomp"; sc["tool_collision"] = P311.S.CFG["scene"]["tool_collision"]; return sc
    C.scene5 = scene_with_phys; C.run_all(x.k)
    # chain continuation and stage bookkeeping are handled inside select_source / propose_set / execute; the index carries the route table


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    main()
