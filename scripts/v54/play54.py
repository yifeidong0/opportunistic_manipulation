"""Phase 5.4 play collectors on the 10 mm rail (CLAUDE_INSTRUCTIONS_54 §4; PLAN_54 §4). Import order matters: scene54 rewrites the
registered layout before play52 installs it.
  Uniform54   play52 arm U52 (uniform archive / root reset, uniform library draws), unchanged code, rail layout
  Graph54     play53 V12c (lying-source Thompson bandit over (support face, pivot family) with the 5.3 yield priors + Go-Explore cell archive)
  Balanced54  grouped collector: every decision is one GROUP executed from one restored source. The group type is chosen by charged-tick
              deficit so that FLIP groups and PLANAR groups each receive 50 % of the group ticks.
              flip   route by tick deficit among table pivot (tpivot) / fixture pivot (seat → hpivot on the rail) / table-edge flip (eflip5:
                     transport-to-edge + overhang + flip; its own state machine); each route's share of the flip half is bounded to [0.20, 0.47].
                     Fixture route: stage 1 seat (base + 1 matched perturbation) when the source is not seated, and the NEXT decision continues
                     from the child that reached the rail (gap < 1 cm or hand-off); stage 2 hpivot from a seated source. Pivot stages execute
                     K = 3 siblings: base + 2 matched perturbations (Phase 4.1 ranges: contact point 3–10 mm, approach ±12°, roll ±25°,
                     preload ±3 mm, speed, arc / length ±15 %, push direction ±15°). Pivot bases are resampled until the planned moment arm lies
                     in [0.08, 0.12) or [0.16, 0.20) m (Phase 5.3 diagnostic; at most 12 tries, then accepted).
              planar sub-type by deficit among yaw clockwise / yaw counter-clockwise / short translation (slide 2–5 cm) / long translation
                     (slide 6–12 cm); base + 2 matched perturbations; with probability 0.3 a matched inward-poke control (2 cm, no-motion / sliding
                     boundary) at the base patch. Sources: half near the rail or the table edge (gap / margin < 3 cm), half anywhere.
              sources stable archived states (lying faces 0.85 / end faces 0.15 for flip groups); a new canonical root with probability 0.1.
              novelty the play52 signature (+ route / stage / axis / gap / overhang); a base whose signature was executed before is skipped;
                     siblings are labelled matched and never counted as new coverage.
  P39_CTX=p54 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src OMP_NUM_THREADS=1 \\
    python scripts/v54/play54.py --arm Balanced54 --seed 0 --ticks 40000 --out results/phase_5_4/runs/main/Balanced54_s0"""
import argparse, hashlib, json, sys, time
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v54"); sys.path.insert(0, "scripts/v53"); sys.path.insert(0, "scripts/v52"); sys.path.insert(0, "scripts/v51"); sys.path.insert(0, "scripts/v5")
import scene54 as S54                                                                                # must precede play52 / play53
import play53 as P53
P52 = P53.P52; P51 = P53.P51; P5 = P53.P5; P311 = P53.P311; P38 = P53.P38; D = P53.D; CFG52 = P53.CFG52
from opportunistic_play.common import wxyz_to_R
assert P52.LAYOUT["version"] == "layout54_v1", P52.LAYOUT["version"]

PLAY54_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
ARMS = ("Uniform54", "Graph54", "Balanced54")
CFG54 = dict(flip_share=0.5, routes=("table", "fixture", "edge"), route_bounds=(0.20, 0.47), planar=("yaw_cw", "yaw_ccw", "trans_short", "trans_long"), trans_short=(0.02, 0.05), trans_long=(0.06, 0.12),
             k_pivot=3, k_seat=2, k_planar=3, p_control=0.3, p_new_root=0.10, p_near=0.5, near_m=0.03, lying_w=0.85, moment_bins=((0.08, 0.12), (0.16, 0.20)), moment_tries=12, block_after=6, block_for=20)
FAM_OF = dict(table="tpivot", fixture="hpivot", edge="eflip5")


class Collector54(P53.Collector53):
    """Balanced54 (see module doc). Reuses the 5.3 / 5.2 / 5.1 machinery (archive, registry, signatures, annotations, shards, resume)."""

    def __init__(self, ns, split, grasp, out, seed, budget, fams):
        super().__init__(ns, split, grasp, "V12c", out, seed, budget, fams, dedup=True); self.arm53 = "Balanced54"; self.reg.run_id = f"Balanced54s{seed}"
        self.alloc = defaultdict(float); self.fc_route = defaultdict(int); self.fc_lying = defaultdict(int); self.groups = defaultdict(int); self.chain = None; self.cur = None; self.fail_streak = defaultdict(int); self.blocked = {}; self.n_matched = 0; self.n_skipped = 0
        st = self.run / "balanced54.json"
        if st.exists():                                                                                 # resume the allocation counters (the registry holds everything else)
            j = json.loads(st.read_text()); self.alloc.update(j["alloc"]); self.fc_route.update(j["fc_route"]); self.fc_lying.update(j["fc_lying"]); self.groups.update(j["groups"]); self.n_matched = j.get("n_matched", 0); self.n_skipped = j.get("n_skipped", 0)

    # ------------------------------------------------------------------ helpers
    def near(self, d):
        return (d.get("step_gap") is not None and d["step_gap"] < CFG54["near_m"]) or (d.get("edge_margin") is not None and d["edge_margin"] < CFG54["near_m"])

    def pick_route(self, rng):
        tot = sum(self.alloc[f"flip_{r}"] for r in CFG54["routes"]) or 1.0; share = {r: self.alloc[f"flip_{r}"] / tot for r in CFG54["routes"]}; lo, hi = CFG54["route_bounds"]
        ok = [r for r in CFG54["routes"] if self.blocked.get(r, -1) < self.decisions]
        under = [r for r in ok if share[r] < lo]
        if under:
            return under[int(rng.integers(len(under)))]
        cand = [r for r in ok if share[r] < hi] or ok or list(CFG54["routes"]); return min(cand, key=lambda r: (share[r], rng.random()))

    def pick_planar(self, rng):
        return min(CFG54["planar"], key=lambda s: (self.alloc[f"planar_{s}"], rng.random()))

    def draw_source(self, rng, flip):
        st = self.stable_entries() or self.ok_entries()
        if not st:
            return None
        if flip:
            w = np.array([(CFG54["lying_w"] if e["d"].get("support") not in ("+c0", "-c0") else 1 - CFG54["lying_w"]) / np.sqrt(1.0 + self.visits53[e["state_id"]]) for e in st])
        else:
            near = [e for e in st if self.near(e["d"])]; st = near if (near and rng.random() < CFG54["p_near"]) else st; w = np.array([1.0 / np.sqrt(1.0 + self.visits53[e["state_id"]]) for e in st])
        w /= w.sum(); e = st[int(rng.choice(len(st), p=w))]; self.visits53[e["state_id"]] += 1; return e

    # ------------------------------------------------------------------ source selection: one group per decision
    def select_source(self, rng):
        ok = self.ok_entries(); self.cur = None
        if self.chain is not None:                                                                       # fixture route stage 2 from the child that reached the rail
            e, route = self.chain; self.chain = None
            if e["invalid"] < 2:
                self.cur = dict(kind="flip", route=route, stage=2); return e, f"flip_{route}_s2", dict(chain=True), None
        if not ok or rng.random() < CFG54["p_new_root"]:
            flip = self.alloc["flip"] <= self.alloc["planar"]; self.cur = dict(kind="flip" if flip else "planar", route=self.pick_route(rng) if flip else None, sub=None if flip else self.pick_planar(rng), stage=None); return None, "group_root", {}, None
        flip = self.alloc["flip"] <= self.alloc["planar"]
        if flip:
            route = self.pick_route(rng)
            if route == "fixture":
                seated = [e for e in ok if P52.Collector52.pre_pivot_ok(self, "fixture", e["d"])]
                if seated and rng.random() < 0.7:
                    e = seated[int(rng.integers(len(seated)))]; self.visits53[e["state_id"]] += 1; self.cur = dict(kind="flip", route=route, stage=2); return e, "flip_fixture_s2", dict(seated=True), None
            e = self.draw_source(rng, True); self.cur = dict(kind="flip", route=route, stage=1 if route == "fixture" else 2 if route == "edge" else 1); return e, f"flip_{route}", dict(src_face=e["d"].get("support")), None
        sub = self.pick_planar(rng); e = self.draw_source(rng, False); self.cur = dict(kind="planar", sub=sub); return e, f"planar_{sub}", dict(src_face=e["d"].get("support"), near=bool(self.near(e["d"]))), None

    # ------------------------------------------------------------------ proposals of a group
    def _accept(self, u, src_cell, d, chosen, matched=False):
        key, vec = self.sig52(u, src_cell, d)
        if not matched:
            prior = self.cache["vecs"].get(f"{src_cell}|{u['family']}", []); dmin = float(min([np.linalg.norm(vec - v) for v in prior] + [np.inf]))
            if self.cache["keys"].get(key, 0) > 0 or dmin < D.FREEZE["novelty_threshold"] or key in {c[0] for c in chosen}:
                return None
        return key, vec

    def propose_set(self, m, geom, rng, bucket, e, K):
        if not (bucket.startswith("flip_") or bucket.startswith("planar_") or bucket == "group_root"):
            return super().propose_set(m, geom, rng, bucket, e, K)
        cur = self.cur or {}; d = e["d"]; src_cell = e["node51"]; self._g_body = wxyz_to_R(m["q"]).inv().apply(np.array([0.0, 0.0, 1.0])); props = []; chosen = []
        if cur.get("kind") == "flip":
            route = cur["route"]; stage = cur.get("stage") or 1
            if route == "fixture" and not P52.Collector52.pre_pivot_ok(self, "fixture", d):
                fam = "seat"; k = CFG54["k_seat"]; stage = 1
            else:
                fam = FAM_OF[route]; k = CFG54["k_pivot"]; stage = 2 if route != "table" else 1
            base = None
            for t in range(CFG54["moment_tries"] + 4):
                us = self.one(fam, m, geom, self.obj, self.bx, rng)
                if not us:
                    continue
                u = dict(us[0], route=route, stage=stage, group="flip", sib=0, pert=dict(kind="base"))
                if fam in ("tpivot", "hpivot") and t < CFG54["moment_tries"]:
                    ma = self.moment_arm_of(m, u)
                    if ma is None or not any(lo <= ma < hi for lo, hi in CFG54["moment_bins"]):
                        self.stats53["moment_filtered"] += 1; continue
                acc = self._accept(u, src_cell, d, chosen)
                if acc is None:
                    self.n_skipped += 1; self.stats53["skipped_duplicate"] += 1; continue
                base = u; props.append((u, "accepted", acc[0], acc[1])); chosen.append((acc[0], acc[1], u)); break
            if base is not None:
                for j in range(1, k):
                    v, pert = self.perturb({kk: vv for kk, vv in base.items() if kk not in ("sib", "pert")}, self.obj, rng); v = dict(v, route=route, stage=stage, group="flip", sib=j, pert=pert, matched=True); acc = self._accept(v, src_cell, d, chosen, matched=True); props.append((v, "matched", acc[0], acc[1])); self.n_matched += 1
            self.groups[f"flip_{route}_{fam}"] += int(bool(props))
        else:
            sub = cur.get("sub") or "trans_short"; fam = "yawarc" if sub.startswith("yaw") else "slide"; base = None
            for t in range(16):
                us = self.one(fam, m, geom, self.obj, self.bx, rng)
                if not us:
                    continue
                u = dict(us[0], route=None, stage=None, group="planar", planar=sub, sib=0, pert=dict(kind="base"))
                if fam == "yawarc" and (float(u.get("yaw_sign", 1.0)) > 0) != (sub == "yaw_ccw") and t < 12:
                    continue
                if fam == "slide":
                    lo, hi = CFG54[sub]; u["L"] = float(rng.uniform(lo, hi))
                acc = self._accept(u, src_cell, d, chosen)
                if acc is None:
                    self.n_skipped += 1; self.stats53["skipped_duplicate"] += 1; continue
                base = u; props.append((u, "accepted", acc[0], acc[1])); chosen.append((acc[0], acc[1], u)); break
            if base is not None:
                for j in range(1, CFG54["k_planar"]):
                    v, pert = self.perturb({kk: vv for kk, vv in base.items() if kk not in ("sib", "pert")}, self.obj, rng); v = dict(v, route=None, stage=None, group="planar", planar=sub, sib=j, pert=pert, matched=True)
                    if fam == "slide":
                        lo, hi = CFG54[sub]; v["L"] = float(np.clip(v.get("L", base["L"]), lo, hi))
                    acc = self._accept(v, src_cell, d, chosen, matched=True); props.append((v, "matched", acc[0], acc[1])); self.n_matched += 1
                if "a" in base and rng.random() < CFG54["p_control"]:
                    ctrl = dict({kk: vv for kk, vv in base.items() if kk not in ("sib", "pert", "yaw_sign", "Phi")}, family="poke", tag="control_inward", L=0.02, d=list(np.asarray(base["a"], float)), Phi=0.0, control=True, group="planar", planar=sub, sib=len(props), pert=dict(kind="control_inward"), matched=True)
                    acc = self._accept(ctrl, src_cell, d, chosen, matched=True); props.append((ctrl, "matched", acc[0], acc[1])); self.n_matched += 1
            self.groups[f"planar_{sub}"] += int(bool(props))
        key = cur.get("route") if cur.get("kind") == "flip" else None
        if cur.get("kind") == "flip":
            self.fail_streak[key] = 0 if props else self.fail_streak[key] + 1
            if self.fail_streak[key] >= CFG54["block_after"]:
                self.blocked[key] = self.decisions + CFG54["block_for"]; self.fail_streak[key] = 0; self.stats53[f"blocked_{key}"] += 1
        for u, st, k_, v_ in props:
            self.reg.append("proposal", dict(proposal_id=self.reg.next_id("proposal"), source_state_id=e["state_id"], source_cell=src_cell, bucket=bucket, route=u.get("route"), stage=u.get("stage"), family=u["family"], signature=k_, status=st, sib=u.get("sib"), group=u.get("group"), planar=u.get("planar"), tick=self.charged))
        self.pending = []; return props

    # ------------------------------------------------------------------ execution: group tick accounting, chain continuation, face-change counts
    def execute(self, e, m, geom, u, key, vec, saved, bucket, verify_of=None):
        n0 = self.charged; trec, ent = super().execute(e, m, geom, u, key, vec, saved, bucket, verify_of=verify_of); dt = self.charged - n0
        if verify_of is None and u.get("group"):
            kind = u["group"]; self.alloc[kind] += dt; self.alloc[f"flip_{u['route']}" if kind == "flip" else f"planar_{u.get('planar')}"] += dt
        if trec is None:
            return trec, ent
        if u.get("family") == "seat" and ent is not None and (P52.Collector52.pre_pivot_ok(self, "fixture", ent["d"]) or str(trec["termination_reason"]).startswith("handoff")) and u.get("sib", 0) == 0:
            self.chain = (ent, "fixture")
        d_src = e["d"]; d_dst = self.states[trec["destination_state_id"]]["phi_raw"]
        ok_fc = bool(trec.get("face_change") and trec.get("stable_after_release") and trec.get("contact_established") and d_dst.get("stable") and d_src.get("support") in P53.FACES and d_dst.get("support") in P53.FACES)
        if ok_fc:
            r = u.get("route") or "planar"; self.fc_route[r] += 1
            if d_src["support"] not in ("+c0", "-c0") and d_dst["support"] not in ("+c0", "-c0"):
                self.fc_lying[r] += 1
        return trec, ent

    def save_index(self, final=False):
        g = self.alloc["flip"] + self.alloc["planar"]
        self.index["balanced54"] = dict(cfg=CFG54, play54=PLAY54_SHA, alloc=dict(self.alloc), flip_share=(self.alloc["flip"] / g if g else None), stable_face_changes_by_route=dict(self.fc_route), lying_to_lying_by_route=dict(self.fc_lying), groups=dict(self.groups), matched_siblings=self.n_matched, skipped_duplicates=self.n_skipped, blocked=dict(self.blocked))
        tmp = self.run / "balanced54.json.tmp"; tmp.write_text(json.dumps(dict(alloc=dict(self.alloc), fc_route=dict(self.fc_route), fc_lying=dict(self.fc_lying), groups=dict(self.groups), n_matched=self.n_matched, n_skipped=self.n_skipped))); tmp.replace(self.run / "balanced54.json")
        super().save_index(final)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=ARMS); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--ticks", type=int, default=10000); ap.add_argument("--out", required=True); ap.add_argument("--k", type=int, default=4); x = ap.parse_args()
    reg = Path("results/phase_5_4/registry/collectors54.json")
    if not reg.exists():
        reg.write_text(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M"), play54=PLAY54_SHA, play53=P53.PLAY53_SHA, play52=P52.PLAY52_SHA, layout=P52.LAYOUT["sha"], arms=dict(Uniform54="play52 U52", Graph54=dict(play53="V12c", cfg=P53.VARIANTS["V12c"]), Balanced54=CFG54)), indent=1, default=str))
    sysd = P5.ASSETS["systems"]["B"]; grasp = P38.CAT["grasps"][P5.ASSETS["chosen_grasp"]]; split = json.loads(P38.P31.split_file().read_text())
    ns = argparse.Namespace(asset=sysd["asset"], tool=P5.ASSETS["tool"], seed=x.seed, pool=30, k=x.k, decisions=10 ** 6, settle=14, scene_limit=10 ** 9, select="uniform", pom=None, reflex=2, p_hold=0.25, mix="{}", scale=None, scenes="single", library=None, arm="M", fixture="step", save_all=True)
    if x.arm == "Uniform54":
        C = P52.Collector52(ns, split, grasp, "U52", x.out, x.seed, x.ticks, P51.FAMS_LIB, dedup=True)
    elif x.arm == "Graph54":
        C = P53.Collector53(ns, split, grasp, "V12c", x.out, x.seed, x.ticks, P51.FAMS_LIB, dedup=True)
    else:
        C = Collector54(ns, split, grasp, x.out, x.seed, x.ticks, P51.FAMS_LIB)
    P51.CFG["min_disk_gb"] = 5.0; _scene5 = C.scene5

    def scene_with_phys(i):
        sc = _scene5(i); sc["phys"] = C.phys5; sc["collision"] = "decomp"; sc["tool_collision"] = P311.S.CFG["scene"]["tool_collision"]; sc["layout54"] = P52.LAYOUT["sha"]; return sc
    C.scene5 = scene_with_phys; C.index_extra = dict(arm54=x.arm); C.run_all(x.k)
    f = Path(x.out) / "index.json"
    if f.exists():
        I = json.loads(f.read_text()); I["arm54"] = x.arm; I["layout54"] = P52.LAYOUT["sha"]; I["play54"] = PLAY54_SHA; tmp = f.with_suffix(".tmp"); tmp.write_text(json.dumps(I)); tmp.replace(f)


if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    main()
