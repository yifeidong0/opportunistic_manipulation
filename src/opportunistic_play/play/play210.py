"""Phase 2.10 goal-free play with selectable exploration arms, on top of the Phase 2.9 collector (play29.Collector): every decision draws a proposal
pool, the arm picks K proposals to simulate from the saved state (labelled counterfactuals, counted in the interaction budget), and the object continues
from one of them. Scenes: the 600 training fixture recipes of SPLITS_210.json (1 or 2 boxes) and empty scenes, a third each.

Arms (equal tick budgets; the budget counts every simulated tick of every labelled rollout, settling included):
  A uniform     K random feasible proposals; continue from a random one.
  B uncertainty disagreement of the world-model ensemble over each proposal's rollout (rotation and position spread, ranked within the pool);
                2 of K random, the rest by disagreement; continue from the rarest realised outcome (as C, D).
  C coverage    B's 2 random + 2 by disagreement + 4 by novelty of the predicted effect (planar displacement, turn about the vertical, tilt, fixture
                contact) and of the predicted contact transition (fixture contact, support change), counts from this job's realised outcomes;
                continue from the rarest realised outcome.
  D transfer    C with one novelty slot replaced by the contact-effect transfer score T(a) (bench210/transfer210.py) and 20 % of the pool drawn from
                retrieved archive contacts of other tools, remapped to this tool by instantiation (unreachable remaps are dropped by the arm's IK walk).
B-D keep a floor of 2 fixture-engaging proposals (predicted fixture contact) when a fixture is in the scene. 20 % of the decisions aim the proposal
sampler at a translation instead of a rotation. No benchmark goal is used.
  python -m opportunistic_play.play.play210 --asset A --tool ycb:042_adjustable_wrench --arm C --budget 40000 --seed 1 --out results/oplay210/play/C/A/T/ds"""
from __future__ import annotations

import argparse, hashlib, json, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.common import split_file, wxyz_to_R
from opportunistic_play.envs.scenes29 import start_pose, world_hull
from opportunistic_play.play.play29 import Collector, atomic_json, atomic_savez

SPLITS = Path(__file__).resolve().parents[3] / "docs" / "cross_effector_wm_2_10" / "SPLITS_210.json"


def effect_bin(dxy_cm, dyaw_deg, tilt_deg, fix):
    b = lambda x, e: int(np.searchsorted(e, x))
    return f"p{b(dxy_cm, [0.5, 2, 5])}y{b(abs(dyaw_deg), [5, 20, 45])}t{b(tilt_deg, [10, 30, 60])}f{int(fix)}"


def trans_key(fix, support_change, robot):
    return f"F{int(fix)}S{int(support_change)}R{int(robot)}"


class Collector210(Collector):
    def __init__(self, a, split):
        super().__init__(a, split); S = json.loads(Path(a.splits).read_text()); self.recipes = S["fixtures"]["train"]; self.wm = None; self.lib = None
        self.ecount = {}; self.tcount = {}
        import opportunistic_play.planning.mpc28 as M28                          # the play planner is MPC210 (masked goals, twist-ranked samples); play29 builds it through make_planner
        if not getattr(M28.make_planner, "_p210", False):
            orig = M28.make_planner
            def mp(policy, env, u, g, obj, tool, wm, lib, planner, **kw):
                return orig(policy, env, u, g, obj, tool, wm, lib, dict(planner, mpc29=True, mpc210=True, twist_geo=True), **kw)
            mp._p210 = True; M28.make_planner = mp
        if a.arm in "BCD":
            from opportunistic_play.models.wm28 import load_any
            self.wm = load_any(a.wm)
        if a.arm == "D":
            from opportunistic_play.bench210.transfer210 import TransferLibrary
            self.lib = TransferLibrary.load(a.library, a.asset)

    def scene(self, i):
        s = int(hashlib.sha256(f"{self.a.seed}:{self.a.asset}:{self.a.tool}:{self.a.arm}:{i}".encode()).hexdigest(), 16) % (2 ** 31); rng = np.random.default_rng(s)
        for _ in range(200):
            ip, yaw, xy, Rs = start_pose(rng, self.entry, self.cfg); V = world_hull(self.V, Rs, xy); u = rng.random()
            if u < 1 / 3:
                bx, rec = [], None
            else:
                pool = [r for r in self.recipes if r["n"] == (1 if u < 2 / 3 else 2)]; rec = pool[int(rng.integers(len(pool)))]; bx, _ = realize(rec, V)
                if bx is None:
                    continue
            return dict(seed=s, n=len(bx), arrangement=(rec["arrangement"] if rec else "none"), recipe=(rec["hash"] if rec else None), holdout=False, fixtures=bx, pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={})
        raise RuntimeError("no scene")

    def intention(self, rng, Rc):
        self._trans = rng.random() < 0.2
        return super().intention(rng, Rc)

    def pool(self, pl, m, Rc, R_goal, fx, rng):
        from opportunistic_play.bench210.goals210 import GoalSpec
        if getattr(self, "_trans", False):
            com = np.asarray(m["p"], float) + Rc.apply(np.asarray(pl.obj.hull.center_mass, float)); ph = rng.uniform(-np.pi, np.pi); pl.set_goal(GoalSpec(p=com[:2] + rng.uniform(0.05, 0.15) * np.array([np.cos(ph), np.sin(ph)])))
        else:
            pl.set_goal(GoalSpec(R=R_goal))
        out, kind = super().pool(pl, m, Rc, R_goal, fx, rng)
        if self.lib is not None:                                                    # retrieved contacts of other tools whose effects are still rare here
            for th in self.lib.retrieve(Rc, rng, n=max(1, len(out) // 5), coverage=self.ecount):
                c = pl.gen.instantiate(m, th, source="lib")
                if c is not None:
                    out.append(c)
        return out, kind

    # ---------------------------------------------------------------- predicted effects of a pool
    def _predict(self, pl, cands, m, Rc):
        """World-model ensemble over each proposal from its pre-contact pose (40 ticks): disagreement (rotation deg / 10 + position cm), predicted planar
        displacement (cm), turn about the vertical (deg), tilt of the gravity direction (deg) and contact with a fixture (hull within 5 mm of a box at the end)."""
        from opportunistic_play.envs.fixtures import nearest_point
        from opportunistic_play.envs.robot_controller import waypoint_actions
        K = len(cands); H = 40; core = np.zeros((K, H, 7), np.float32); tp0 = np.zeros((K, 3), np.float32); tR0 = np.zeros((K, 3, 3), np.float32)
        for i, c in enumerate(cands):
            nn = int(c["meta"].get("n_nav", 0)); p0, R0 = c["wps"][nn][0], c["wps"][nn][1]; core[i] = waypoint_actions(p0, R0, list(c["wps"][nn:]), H, c["jaw"], gain=1.0); tp0[i] = p0; tR0[i] = R0.as_matrix()
        if pl.mask_jaw:
            core[..., 6] = 0.0
        self.wm.set_object(pl.obj); self.wm.ensure_effector(self.a.tool); ro = self.wm.rollout_core(self.wm.state_from_measure(m, pl.step_geom), core, tp0, tR0)
        P = ro["cube_p_members"]; dis_r = np.degrees(ro["disagreement"].mean(1)); dis_p = np.linalg.norm(P - P.mean(0, keepdims=True), axis=-1).mean((0, 2)) * 100
        Re = ro["cube_R"][:, -1]; R0m = Rc.as_matrix(); g0 = R0m.T @ np.array([0, 0, -1.0])
        dyaw = np.array([np.degrees(R.from_matrix(Re[i] @ R0m.T).as_euler("zyx")[0]) for i in range(K)]); tilt = np.array([np.degrees(np.arccos(np.clip((Re[i].T @ np.array([0, 0, -1.0])) @ g0, -1, 1))) for i in range(K)])
        dxy = np.linalg.norm(ro["cube_p"][:, -1, :2] - ro["cube_p"][:, 0, :2], axis=1) * 100; fix = np.zeros(K, bool)
        if pl.step_geom:
            com_b = np.asarray(pl.obj.hull.center_mass, float)
            for i in range(K):
                Ri = R.from_matrix(Re[i]); V = pl.obj.world_vertices(Ri, ro["cube_p"][i, -1] - Ri.apply(com_b)); fix[i] = float(nearest_point(V, pl.step_geom)[1].min()) < 0.005
        return dict(dis=dis_r / 10.0 + dis_p, dxy=dxy, dyaw=dyaw, tilt=tilt, fix=fix)

    def label_set(self, pl, cands, m, Rc, rng):
        K = int(self.a.k); n = len(cands); arm = self.a.arm; self._pred = None
        if n <= K or arm == "A":
            return list(range(n)) if n <= K else [int(i) for i in rng.choice(n, K, replace=False)]
        pr = self._predict(pl, cands, m, Rc); self._pred = pr; rank = lambda x: np.argsort(np.argsort(x)) / max(len(x) - 1, 1)
        u = rank(pr["dis"])
        bins = [effect_bin(pr["dxy"][i], pr["dyaw"][i], pr["tilt"][i], pr["fix"][i]) for i in range(n)]; tk = [trans_key(pr["fix"][i], pr["tilt"][i] > 25, True) for i in range(n)]
        nov = np.array([1 / np.sqrt(1 + self.ecount.get(b, 0)) for b in bins]) + np.array([1 / np.sqrt(1 + self.tcount.get(t, 0)) for t in tk])
        src = [c["meta"].get("source") for c in cands]; fixeng = (np.array([s in ("drive", "brace", "slide", "pivot") for s in src]) | pr["fix"]) if pl.step_geom else np.zeros(n, bool)
        pick = [int(i) for i in rng.choice(n, 2, replace=False)]
        def take(order, k):
            for i in order:
                if k <= 0:
                    break
                if int(i) not in pick:
                    pick.append(int(i)); k -= 1
        if arm == "B":
            take(np.argsort(-u), K - 2)
        else:
            take(np.argsort(-u), 2); n_nov = 4 if arm == "C" else 3
            if arm == "D":
                T = self.lib.score(cands, Rc, self.ecount); take(np.argsort(-T), 1)
            take(np.argsort(-(rank(nov) + 0.1 * rng.random(n))), n_nov)
        if pl.step_geom and fixeng.any() and sum(fixeng[i] for i in pick) < 2:     # floor of fixture-engaging proposals
            extra = [int(i) for i in np.flatnonzero(fixeng) if int(i) not in pick][:2 - int(sum(fixeng[i] for i in pick))]; pick = pick[:K - len(extra)] + extra
        for i in range(n):                                                          # what the arm expected of each proposal, kept with its record
            cands[i]["meta"]["pred210"] = dict(dis=round(float(pr["dis"][i]), 3), bin=bins[i], tkey=tk[i], nov=round(float(nov[i]), 3), fix=bool(pr["fix"][i]))
        return pick[:K]

    def rollout(self, pl, c, saved, R_goal, q_pre, sc, mask):
        rec, tl, e1, e2 = super().rollout(pl, c, saved, R_goal, q_pre, sc, mask)
        for k in ("pred210", "pred_lib"):
            if k in c["meta"]:
                rec[k] = c["meta"][k]
        return rec, tl, e1, e2


def note(C, recs):
    """Realised effect and transition counts of a scene's labelled rollouts (the novelty statistics)."""
    for r in recs:
        g = r["graph"]; e = r["effect"]; q0 = R.from_quat(np.asarray(g["q0"])[[1, 2, 3, 0]]); q2 = R.from_quat(np.asarray(g["q2"])[[1, 2, 3, 0]]); dyaw = float(np.degrees((q2 * q0.inv()).as_euler("zyx")[0])); dxy = float(np.linalg.norm(np.asarray(g["p2"])[:2] - np.asarray(g["p0"])[:2]) * 100)
        b = effect_bin(dxy, dyaw, e["tilt_settled"], e["env"]); t = trans_key(e["env"], e["tilt_settled"] > 25, e["contact"] > 0); C.ecount[b] = C.ecount.get(b, 0) + 1; C.tcount[t] = C.tcount.get(t, 0) + 1; r["ebin"] = b; r["tkey"] = t


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--asset", required=True); ap.add_argument("--tool", required=True); ap.add_argument("--arm", required=True, choices=list("ABCD")); ap.add_argument("--budget", type=int, required=True, help="simulated ticks")
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", required=True); ap.add_argument("--wm", default="results/oplay28c/wm/a"); ap.add_argument("--library", default="results/oplay210/lib/archive.npz"); ap.add_argument("--splits", default=str(SPLITS))
    ap.add_argument("--k", type=int, default=8); ap.add_argument("--pool", type=int, default=30); ap.add_argument("--decisions", type=int, default=6); ap.add_argument("--settle", type=int, default=14); ap.add_argument("--p-hold", dest="p_hold", type=float, default=0.25); ap.add_argument("--mix", default="{}"); ap.add_argument("--reflex", type=int, default=2); ap.add_argument("--scale", default=""); ap.add_argument("--scene-limit", dest="scene_limit", type=float, default=150.0)
    a = ap.parse_args(); a.select = "active" if a.arm != "A" else "uniform"; a.pom = None; a.scenes = "mixed"
    split = json.loads(split_file().read_text()); assert a.asset in split["train"] + split.get("dev_exposed", []), "play runs on training and development objects only"
    S = json.loads(Path(a.splits).read_text()); assert a.tool in S["tools"]["train"], "play uses training tools only"
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"; C = Collector210(a, split)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(a), split=str(split_file())), episodes=[], scenes=[], seconds=0.0, counts={}, ecount={}, tcount={}, ticks=0)
    C.counts = dict(I.get("counts", {})); C.ecount = dict(I.get("ecount", {})); C.tcount = dict(I.get("tcount", {})); i = len(I["scenes"]); t_job = time.time(); base = float(I["seconds"])
    while int(I["ticks"]) < a.budget:
        t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); note(C, recs); fn = f"sc_{i:05d}.npz"; fr = f"rec_{i:05d}.json"
        arrs = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}
        if arrs:
            atomic_savez(out / fn, **arrs)
        atomic_json(recs, out / fr); F = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]]; ticks = int(sum(r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0) for r in recs))
        I["episodes"] += [dict(file=fn, key=j, effector_id=a.tool, n_ticks=int(len(z["action"])), fixtures=F, scene=i) for j, z in enumerate(trajs)]
        I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=ticks, play_version="2.10", arm=a.arm)); I["ticks"] = int(I["ticks"]) + ticks; I["seconds"] = base + time.time() - t_job; I["counts"] = C.counts; I["ecount"] = C.ecount; I["tcount"] = C.tcount; atomic_json(I, f); i += 1
        if stat.get("invalid") and len(I["scenes"]) > 50 and sum(s["stat"].get("invalid", 0) for s in I["scenes"]) > 0.8 * len(I["scenes"]):
            break
    print("done", len(I["scenes"]), "scenes", sum(s["n_rec"] for s in I["scenes"]), "records", I["ticks"], "simulated ticks", sum(e["n_ticks"] for e in I["episodes"]), "saved", round(I["seconds"]), "s", flush=True)


if __name__ == "__main__":
    main()
