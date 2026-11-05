"""E2: matched full-play sessions of the Phase 2.10b arms (A uniform, D Phase 2.10 library, E geometry-aware atlas, F shuffled atlas) with full
instrumentation. Same play code as Phase 2.10b (play210b.Collector210b, unchanged policies); only the scene seeds are arm-independent, so every arm
starts from identical scenes, and every proposal, its feasibility, the arm's selection, the executed branch and its realised mode are logged, with the
per-tick joint positions, object pose and simulated contact forces of every executed branch (for exact full-play replay videos).
Scenes: flat_nofix = the flat wide box without a fixture; pivot_wall = the wood block with the frozen wall recipe (DESIGN_212.json).
  python scripts/v212/e2_play212.py --arm E --tool ycb:011_banana --asset 036_wood_block --scene pivot_wall --seed 1 --budget 4000 --out results/phase_2_12/e2/E/011_banana/pivot_wall/s1/ds"""
import argparse, hashlib, json, os, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.bench210.fixtures210 import realize
from opportunistic_play.common import split_file
from opportunistic_play.diag212.lab import atomic, forces, play_args
from opportunistic_play.envs.scenes29 import start_pose, world_hull
from opportunistic_play.play.play210 import note
from opportunistic_play.play.play210b import Collector210b
from opportunistic_play.play.play29 import atomic_savez

D = json.load(open("results/phase_2_12/DESIGN_212.json")); SP = json.load(open("docs/cross_effector_wm_2_11/SPLITS_210B.json"))


class Collector212(Collector210b):
    def __init__(self, a, split, scene_name):
        super().__init__(a, split); self.scene_name = scene_name; self.rec_wall = None
        if scene_name == "pivot_wall":
            rid = next(s["recipe"] for s in D["states"] if s["asset"] == a.asset and s["fixture"] == "wall"); self.rec_wall = next(r for r in SP["fixtures"]["train"] if r["hash"] == rid)
        self.trace = []; self.ticklog = {}; self._cur = None

    def scene(self, i):
        s = int(hashlib.sha256(f"{self.a.seed}:{self.a.asset}:{self.a.tool}:{self.scene_name}:{i}:212".encode()).hexdigest(), 16) % (2 ** 31); rng = np.random.default_rng(s)   # no arm in the seed
        for _ in range(200):
            ip, yaw, xy, Rs = start_pose(rng, self.entry, self.cfg); V = world_hull(self.V, Rs, xy); bx = []
            if self.rec_wall is not None:
                bx, _ = realize(self.rec_wall, V)
                if bx is None:
                    continue
            return dict(seed=s, n=len(bx), arrangement=("single" if bx else "none"), recipe=(self.rec_wall["hash"] if bx else None), holdout=False, fixtures=bx, pose=ip, yaw_deg=yaw, xy=xy, q_start_xyzw=Rs.as_quat().tolist(), rejected={})
        raise RuntimeError("no scene")

    def pool(self, pl, m, Rc, R_goal, fx, rng):
        out, kind = super().pool(pl, m, Rc, R_goal, fx, rng)
        self._dec = dict(kind=kind, proposed=[dict(src=c["meta"].get("source"), atlas=c["meta"].get("atlas")) for c in out], walked={}, selected=None); self.trace.append(self._dec)
        for k, c in enumerate(out):
            c["meta"]["_k212"] = k
        return out, kind

    def walk(self, pl, c, m):
        q = super().walk(pl, c, m); self._dec["walked"][c["meta"].get("_k212")] = q is not None; return q

    def label_set(self, pl, cands, m, Rc, rng):
        sel = super().label_set(pl, cands, m, Rc, rng); self._dec["selected"] = [cands[int(j)]["meta"].get("_k212") for j in sel]; return sel

    def rollout(self, pl, c, saved, R_goal, q_pre, sc, mask):
        env = pl.env
        if not getattr(env, "_wrapped212", False):
            orig = env.step; u = env.unwrapped

            def step(act):
                out = orig(act)
                if self._cur is not None:
                    mm = u.measure(); self._cur["qpos"].append(np.asarray(u.agent.robot.get_qpos()[0].cpu().numpy(), np.float32)); self._cur["p"].append(np.asarray(mm["p"], np.float32))
                    self._cur["q"].append(np.asarray(mm["q"], np.float32)); f = forces(mm); self._cur["Fr"].append(f["robot"] or [np.nan] * 7); self._cur["Fs"].append(f["step"] or [np.nan] * 7)
                return out
            env.step = step; env._wrapped212 = True
        self._cur = dict(qpos=[], p=[], q=[], Fr=[], Fs=[])
        rec, tl, e1, e2 = super().rollout(pl, c, saved, R_goal, q_pre, sc, mask)
        k = len(self.ticklog); self.ticklog[k] = self._cur; self._cur = None; rec["k212"] = c["meta"].get("_k212"); rec["tick_key"] = k; rec["decision_trace"] = len(self.trace) - 1
        return rec, tl, e1, e2


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--arm", required=True, choices=list("ADEF")); ap.add_argument("--tool", required=True); ap.add_argument("--asset", required=True); ap.add_argument("--scene", required=True)
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--budget", type=int, default=4000); ap.add_argument("--out", required=True)
    ap.add_argument("--freeze-atlas", action="store_true", help="diagnostic (DESIGN_212_ext2): no online update of the atlas from the new tool's outcomes (B-local events and realisation calibration)"); x = ap.parse_args()
    a = play_args(x.asset, x.tool, x.arm, x.seed); a.select = "active" if x.arm != "A" else "uniform"; split = json.loads(split_file().read_text()); out = Path(x.out); out.mkdir(parents=True, exist_ok=True); f = out / "index.json"
    C = Collector212(a, split, x.scene)
    I = json.loads(f.read_text()) if f.exists() else dict(manifest=dict(object_spec=C.spec, args=vars(x), design_sha=D["sha256"]), episodes=[], scenes=[], seconds=0.0, counts={}, ecount={}, tcount={}, ticks=0)
    C.counts = dict(I.get("counts", {})); C.ecount = dict(I.get("ecount", {})); C.tcount = dict(I.get("tcount", {})); i = len(I["scenes"]); t_job = time.time(); base = float(I["seconds"])
    if C.atlas is not None:
        C.atlas.restore(I.get("atlas_b"))
        if x.freeze_atlas:
            C.atlas.update = lambda *args, **kw: None
    while int(I["ticks"]) < x.budget:
        C.trace = []; C.ticklog = {}; t0 = time.time(); sc, recs, trajs, stat = C.run_scene(i); note(C, recs)
        arr = {f"{k}/{n}": np.asarray(v, np.float32) for k, lg in C.ticklog.items() for n, v in lg.items()}
        if arr:
            atomic_savez(out / f"ticks_{i:05d}.npz", **arr)
        tr = {f"{j}/{k}": v for j, z in enumerate(trajs) for k, v in z.items()}                 # the Phase 2.10b training format (WM fine-tuning in E4)
        if tr:
            atomic_savez(out / f"sc_{i:05d}.npz", **tr)
        I["episodes"] += [dict(file=f"sc_{i:05d}.npz", key=j, effector_id=x.tool, n_ticks=int(len(z["action"])), fixtures=[dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in sc["fixtures"]], scene=i) for j, z in enumerate(trajs)]
        atomic(out / f"trace_{i:05d}.json", C.trace); atomic(out / f"rec_{i:05d}.json", recs); ticks = int(sum(r["effect"]["ticks"] + r["effect"].get("settle_ticks", 0) for r in recs))
        I["scenes"].append(dict(sc, n_rec=len(recs), stat=stat, wall=round(time.time() - t0, 1), ticks=ticks, play_version="2.12", arm=x.arm)); I["ticks"] = int(I["ticks"]) + ticks; I["seconds"] = base + time.time() - t_job
        I["counts"] = C.counts; I["ecount"] = C.ecount; I["tcount"] = C.tcount
        if C.atlas is not None:
            I["atlas_b"] = C.atlas.state()
        atomic(f, I); i += 1
        if len(I["scenes"]) > 30:
            break
    print("done", len(I["scenes"]), "scenes", I["ticks"], "ticks", flush=True)


if __name__ == "__main__":
    main()
