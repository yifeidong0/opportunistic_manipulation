"""Phase 2.10b goal-free play for the H1 adaptation study: the Phase 2.10 collector (play210.Collector210) with 0/1-fixture scenes and two more arms.

Arms (equal simulated-tick budgets, counterfactual branches included; same proposal machinery, IK walk and rollout rules):
  A  (P0) uniform feasible contacts
  B  (P1) world-model ensemble disagreement
  C  (P2) disagreement + effect / contact-transition novelty
  D  (P3) Phase 2.10 cross-tool library (bench210/transfer210.py), unchanged
  E  (P4) geometry-aware contact-effect transfer (bench210b/atlas210b.py): 150 raw contacts are sampled on the current object, scored by the
          atlas transfer score T (canonical contact geometry -> source contact-mode distribution, blended with B's own outcomes, times B's
          realisation rate and mode rarity); the 6 best (at most 2 per predicted mode) are instantiated with B's geometry and put FIRST in the
          pool, so the IK walk (which stops after 2/3 of the pool is feasible) sees them. Labelled set: 2 random, 2 disagreement, 2 by T over the
          whole pool, 2 by novelty, fixture floor; after each rollout the realised mode updates B's calibration and B-local atlas.
  F  (P5) E with the atlas mode labels shuffled across events (same marginals, no geometry-effect relation): causal control for transfer.
  G  (H2-play-on) E + goal selection by the play-learned reachability V: each decision draws 24 candidate effect goals (random stable poses of the
          object with random yaw, planar moves of 6-15 cm, or both) and aims the proposal sampler at the one on the reachability frontier
          (score = ensemble std of V + 0.5 x (1 - 2 |V - 0.5|), V within 2 primitives from the measured state); proposals, labelled set and rollout
          as in E. Reachable-but-not-mastered goals, not the easiest ones.
  H  (H2-play-geometry) G with the goal chosen by a distance heuristic of equal budget: the candidate whose normalised distance
          (rotation / 120 deg + move / 15 cm) is closest to 1.
Scenes: half without a fixture, half with one training single-box recipe (SPLITS_210B.json). No benchmark goal is used.
  python -m opportunistic_play.play.play210b --asset A --tool ycb:011_banana --arm E --budget 5000 --seed 1 --out results/oplay210b/play/E/s1/A/011_banana/ds"""
from __future__ import annotations

import argparse, hashlib, json, time
from pathlib import Path

import numpy as np

from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.bench210b.atlas210b import MODES, Atlas, features, mode_of
from opportunistic_play.common import split_file, wxyz_to_R
from opportunistic_play.envs.scenes29 import start_pose, world_hull
from opportunistic_play.play.play29 import atomic_json, atomic_savez
from opportunistic_play.play.play210 import Collector210, note

SPLITS = Path(__file__).resolve().parents[3] / "docs" / "cross_effector_wm_2_11" / "SPLITS_210B.json"


class Collector210b(Collector210):
    def __init__(self, a, split):
        arm = a.arm; a.arm = {"E": "C", "F": "C", "G": "C", "H": "C"}.get(arm, arm)                    # parent set-up (world model for B-F, library for D)
        super().__init__(a, split); a.arm = arm
        S = json.loads(Path(a.splits).read_text()); fs = getattr(a, "fixtures", "mixed"); self.recipes = [dict(r, n=1) for r in S["fixtures"]["train" if fs == "mixed" else ("train" if fs == "none" else fs)]]; self.atlas = None
        self.p_fix = {"mixed": 0.5, "none": 0.0}.get(fs, 1.0)                     # held-out WM test pool: fixture-free, or always one box of the given set
        if arm in "EFGH":
            self.atlas = Atlas.load(a.atlas, shuffle=(arm == "F"), seed=a.seed)
        if arm in "GH":
            from opportunistic_play.bench210b.goals210b import stable_table
            TB = json.loads(split_file().read_text()); self.table = stable_table(TB["objects"][a.asset])[0]; self.vn = None
            if arm == "G":
                from opportunistic_play.bench210b.value210b import VNet, tool_extents
                self.vn = VNet.load(a.value); self.te = tool_extents(a.tool)
        self.geo = (np.asarray(self.V, float), None)

    def scene(self, i):
        s = int(hashlib.sha256(f"{self.a.seed}:{self.a.asset}:{self.a.tool}:{self.a.arm}:{i}:210b".encode()).hexdigest(), 16) % (2 ** 31); rng = np.random.default_rng(s)
        for _ in range(200):
            ip, yaw, xy, Rs = start_pose(rng, self.entry, self.cfg); V = world_hull(self.V, Rs, xy)
            if rng.random() >= self.p_fix:
                bx, rec = [], None
            else:
                rec = self.recipes[int(rng.integers(len(self.recipes)))]; bx, _ = realize(rec, V)
                if bx is None:
                    continue
            return dict(seed=s, n=len(bx), arrangement=("single" if rec else "none"), recipe=(rec["hash"] if rec else None), holdout=False, fixtures=bx, pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={})
        raise RuntimeError("no scene")

    def _feat(self, pl, th, m, Rc, fx):
        return features(th, Rc, m["p"], np.asarray(pl.obj.hull.vertices, float), np.asarray(pl.obj.hull.center_mass, float), float(pl.obj.size), [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in (fx or [])])

    def _choose_goal(self, pl, m, Rc, fx, rng):
        """H2-play: candidate effect goals and the chosen one (G: reachability frontier of V; H: distance heuristic)."""
        from opportunistic_play.bench210.goals210 import GoalSpec
        from scipy.spatial.transform import Rotation as Rr
        com_b = np.asarray(pl.obj.hull.center_mass, float); com = np.asarray(m["p"], float) + Rc.apply(com_b); C = []
        for _ in range(24):
            u_ = rng.random(); j = self.table[int(rng.integers(len(self.table)))]; Rg = Rr.from_rotvec([0, 0, rng.uniform(-np.pi, np.pi)]) * j[1]; ang = rng.uniform(-np.pi, np.pi); pg = com[:2] + rng.uniform(0.06, 0.15) * np.array([np.cos(ang), np.sin(ang)])
            C.append((Rg if u_ < 0.75 else None, pg if u_ >= 0.5 else None))
        if self.a.arm == "G":
            from opportunistic_play.bench210b.value210b import vfeat
            fxl = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in (fx or [])]
            X = np.stack([vfeat(np.asarray(pl.obj.hull.vertices, float), com_b, float(pl.obj.size), self.te, Rc, com, g[0], g[1], fxl) for g in C]); P, S = self.vn.predict(X)
            sc = S[:, 1] + 0.5 * (1 - 2 * np.abs(P[:, 1] - 0.5)); k = int(np.argmax(sc + 1e-6 * rng.random(len(C)))); info = dict(V=float(P[k, 1]), std=float(S[k, 1]))
        else:
            dist = np.array([(np.degrees((g[0] * Rc.inv()).magnitude()) / 120.0 if g[0] is not None else 0.0) + (np.linalg.norm(g[1] - com[:2]) / 0.15 if g[1] is not None else 0.0) for g in C])
            k = int(np.argmin(np.abs(dist - 1.0) + 1e-6 * rng.random(len(C)))); info = dict(dist=float(dist[k]))
        Rg, pg = C[k]; pl.set_goal(GoalSpec(R=Rg, p=pg)); self._vR = Rg if Rg is not None else Rc; self._vinfo = dict(info, mask_R=Rg is not None, mask_p=pg is not None)
        return self._vR

    def pool(self, pl, m, Rc, R_goal, fx, rng):
        if self.a.arm in "GH":
            from opportunistic_play.play.play29 import Collector
            Rg = self._choose_goal(pl, m, Rc, fx, rng); out, kind = Collector.pool(self, pl, m, Rc, Rg, fx, rng)
        else:
            out, kind = super().pool(pl, m, Rc, R_goal, fx, rng)
        if self.atlas is None:
            return out, kind
        raw = [pl.gen.sample_theta(m, rng) for _ in range(150)]; F = np.stack([self._feat(pl, th, m, Rc, fx) for th in raw]); T, P = self.atlas.score(F)
        r = (self.atlas.real + 1) / (self.atlas.tried + 2); u = 1.0 / np.sqrt(1.0 + self.atlas.nB); pick, used = [], set()
        for md in [MODES.index(x) for x in ("tip", "pivot", "fixture", "slide") if x != "fixture" or fx]:   # mode quotas: per target mode, the contacts the atlas rates most likely to produce it
            sc = P[:, md] * r[md] * u[md]; n_md = 0
            for j in np.argsort(-sc):
                if int(j) in used:
                    continue
                c = pl.gen.instantiate(m, raw[int(j)], source="atlas")
                if c is not None:
                    c["meta"]["atlas"] = dict(T=float(T[j]), mode=MODES[md], p=float(P[j, md]), f=[float(x) for x in F[j]]); pick.append(c); used.add(int(j)); n_md += 1
                if n_md >= 2:
                    break
        return pick + out, kind

    def label_set(self, pl, cands, m, Rc, rng):
        if self.atlas is None:
            return super().label_set(pl, cands, m, Rc, rng)
        K = int(self.a.k); n = len(cands)
        fx = getattr(self, "_fx_now", None); F = []
        for c in cands:
            th = c["meta"].get("theta")
            F.append(self._feat(pl, th, m, Rc, fx) if (th is not None and th.get("s") is not None) else np.zeros(12, np.float32))
        T, P = self.atlas.score(np.stack(F)); T = np.where([c["meta"].get("theta") is not None for c in cands], T, 0.0)
        for i, c in enumerate(cands):
            if "atlas" not in c["meta"] and c["meta"].get("theta") is not None:
                c["meta"]["atlas"] = dict(T=float(T[i]), mode=MODES[int(np.argmax(P[i]))], f=[float(x) for x in F[i]])
        if n <= K:
            return list(range(n))
        pr = self._predict(pl, cands, m, Rc); rank = lambda x: np.argsort(np.argsort(x)) / max(len(x) - 1, 1)
        from opportunistic_play.play.play210 import effect_bin, trans_key
        bins = [effect_bin(pr["dxy"][i], pr["dyaw"][i], pr["tilt"][i], pr["fix"][i]) for i in range(n)]; tk = [trans_key(pr["fix"][i], pr["tilt"][i] > 25, True) for i in range(n)]
        nov = np.array([1 / np.sqrt(1 + self.ecount.get(b, 0)) for b in bins]) + np.array([1 / np.sqrt(1 + self.tcount.get(t, 0)) for t in tk])
        pick = [int(i) for i in rng.choice(n, 2, replace=False)]

        def take(order, k):
            for i in order:
                if k <= 0:
                    break
                if int(i) not in pick:
                    pick.append(int(i)); k -= 1
        take(np.argsort(-rank(pr["dis"])), 2); take(np.argsort(-(T + 1e-6 * rng.random(n))), 2); take(np.argsort(-(rank(nov) + 0.1 * rng.random(n))), K - len(pick))
        src = [c["meta"].get("source") for c in cands]; fixeng = (np.array([s in ("drive", "brace", "slide", "pivot") for s in src]) | pr["fix"]) if pl.step_geom else np.zeros(n, bool)
        if pl.step_geom and fixeng.any() and sum(fixeng[i] for i in pick) < 2:
            extra = [int(i) for i in np.flatnonzero(fixeng) if int(i) not in pick][:2 - int(sum(fixeng[i] for i in pick))]; pick = pick[:K - len(extra)] + extra
        for i in range(n):
            cands[i]["meta"]["pred210"] = dict(dis=round(float(pr["dis"][i]), 3), bin=bins[i], tkey=tk[i], nov=round(float(nov[i]), 3), fix=bool(pr["fix"][i]))
        return pick[:K]

    def rollout(self, pl, c, saved, R_goal, q_pre, sc, mask):
        if self.a.arm in "GH":
            R_goal = self._vR                                                    # the chosen effect goal, the one the proposals were aimed at
        rec, tl, e1, e2 = super().rollout(pl, c, saved, R_goal, q_pre, sc, mask)
        if self.a.arm in "GH":
            rec["vgoal"] = dict(self._vinfo)
        if self.atlas is not None and "atlas" in c["meta"]:
            at = c["meta"]["atlas"]; real = mode_of(rec["graph"], rec["effect"]) if rec["effect"]["contact"] > 0 else None
            rec["atlas"] = dict(T=at["T"], intended=at["mode"], realised=real, chosen_by_atlas=c["meta"].get("source") == "atlas")
            if real is not None:
                self.atlas.update(at["f"], at["mode"] if c["meta"].get("source") == "atlas" else None, real)
        return rec, tl, e1, e2

    def run_scene(self, i):
        sc = self.scene(i); self._fx_now = sc["fixtures"]; self.scene = (lambda j, _sc=sc: _sc)
        try:
            return super().run_scene(i)
        finally:
            del self.scene


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--asset", required=True); ap.add_argument("--tool", required=True); ap.add_argument("--arm", required=True, choices=list("ABCDEFGH")); ap.add_argument("--budget", type=int, required=True)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--wm", default="results/oplay210/wm/c5w"); ap.add_argument("--library", default="results/oplay210/lib/archive.npz")
    ap.add_argument("--atlas", default="results/oplay210b/atlas/atlas.npz"); ap.add_argument("--value", default="results/oplay210b/value/v1"); ap.add_argument("--splits", default=str(SPLITS)); ap.add_argument("--k", type=int, default=8); ap.add_argument("--pool", type=int, default=30)
    ap.add_argument("--decisions", type=int, default=6); ap.add_argument("--settle", type=int, default=14); ap.add_argument("--p-hold", dest="p_hold", type=float, default=0.25); ap.add_argument("--mix", default="{}"); ap.add_argument("--reflex", type=int, default=2); ap.add_argument("--scale", default=""); ap.add_argument("--scene-limit", dest="scene_limit", type=float, default=150.0)
    ap.add_argument("--fixtures", default="mixed", choices=["mixed", "none", "train", "id", "ood"]); ap.add_argument("--eval-pool", dest="eval_pool", action="store_true", help="held-out WM test pool: any target and tool (never a training root)")
    a = ap.parse_args(); a.select = "active" if a.arm != "A" else "uniform"; a.pom = None; a.scenes = "mixed"
    split = json.loads(split_file().read_text()); S = json.loads(Path(a.splits).read_text()); assert a.eval_pool or (a.tool in S["tools"]["train"] and a.asset in S["targets"]["train"] + S["targets"]["dev"])
    assert not a.eval_pool or "wmtest" in a.out, "the held-out WM test pool lives under results/oplay210b/wmtest only"
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector210b(a, split)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(a), split=str(split_file())), episodes=[], scenes=[], seconds=0.0, counts={}, ecount={}, tcount={}, ticks=0)
    C.counts = dict(I.get("counts", {})); C.ecount = dict(I.get("ecount", {})); C.tcount = dict(I.get("tcount", {})); i = len(I["scenes"]); t_job = time.time(); base = float(I["seconds"])
    if C.atlas is not None:
        C.atlas.restore(I.get("atlas_b"))
    while int(I["ticks"]) < a.budget:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); note(C, recs); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            atomic_savez(out / fn, **arrs)
        atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]]; ticks = int(sum(r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0) for r in recs))
        I["episodes"] += [dict(file=fn, key=j, effector_id=a.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i) for j, z in enumerate(trajs)]
        I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=ticks, play_version="2.10b", arm=a.arm)); I["ticks"] = int(I["ticks"]) + ticks; I["seconds"] = base + time.time() - t_job
        I["counts"] = C.counts; I["ecount"] = C.ecount; I["tcount"] = C.tcount
        if C.atlas is not None:
            I["atlas_b"] = C.atlas.state()
        atomic_json(I, f); i += 1
        if stat.get("invalid") and len(I["scenes"]) > 50 and sum(s["stat"].get("invalid", 0) for s in I["scenes"]) > 0.8 * len(I["scenes"]):
            break
    print("done", len(I["scenes"]), "scenes", sum(s["n_rec"] for s in I["scenes"]), "records", I["ticks"], "simulated ticks", round(I["seconds"]), "s", flush=True)


if __name__ == "__main__":
    main()
