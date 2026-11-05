"""E1/E3 runner for one frozen state (results/phase_2_12/DESIGN_212.json).
  --role pool : build the state with tool B, sample the 150-candidate pool (tool-agnostic object-frame contact parameters), score it with every ranker
                (atlas, shuffled atlas, Phase 2.10 library, random order) -> e1/<sid>/pool.json. Written before any branch is executed.
  --role B|S  : execute every pool candidate from the same saved state with the new tool B or the source tool S (same contact parameters,
                tool-specific waypoints) -> e1/<sid>/branches_<role>.json + traj_<role>.npz; checkpointed every 20 branches, resumes from them.
  python scripts/v212/e1_run212.py --sid Wrigley_banana_none_p0 --role pool"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
sys.path.insert(0, "src")
from opportunistic_play.diag212.lab import Lab, atomic, jsonable

D = json.load(open("results/phase_2_12/DESIGN_212.json")); E1 = Path("results/phase_2_12/e1")


def save_traj(path, logs):
    arr = {}
    for j, lg in logs.items():
        arr[f"{j}/qpos"] = np.asarray(lg["qpos"], np.float32); arr[f"{j}/p"] = np.asarray(lg["p"], np.float32); arr[f"{j}/q"] = np.asarray(lg["q"], np.float32)
        for key in ("robot", "step"):
            arr[f"{j}/F_{key}"] = np.asarray([f[key] if f.get(key) else [np.nan] * 7 for f in lg["F"]], np.float32).reshape(-1, 7)
    tmp = str(path).replace(".npz", ".tmp.npz"); np.savez_compressed(tmp, **arr); os.replace(tmp, path)


def pool(st, n):
    from opportunistic_play.bench210.transfer210 import TransferLibrary
    from opportunistic_play.bench210b.atlas210b import MODES, Atlas, features
    lab = Lab(st, st["tool_b"]).open()
    try:
        th = lab.sample_pool(n); u = lab.u; Vb = np.asarray(u.obj.hull.vertices, float); cb = np.asarray(u.obj.hull.center_mass, float); fx = [dict(center=b["center"], half=b["half"], yaw=b["yaw"]) for b in st["boxes"]]
        F = np.stack([features(t, lab.Rc, lab.m["p"], Vb, cb, float(u.obj.size), fx) for t in th])
        Pa, _ = Atlas.load(lab.a.atlas).p_mode(F); Ps, _ = Atlas.load(lab.a.atlas, shuffle=True, seed=1).p_mode(F)
        lib = TransferLibrary.load(lab.a.library, st["asset"]); T = lib.score([dict(meta=dict(theta=t)) for t in th], lab.Rc, {}) if len(lib) else np.zeros(len(th))
        body = dict(sid=st["sid"], start_ok=lab.start_ok, m=dict(p=np.asarray(lab.m["p"]).tolist(), q=np.asarray(lab.m["q"]).tolist()), modes=list(MODES), thetas=[jsonable(t) for t in th], features=F.round(4).tolist(),
                    p_atlas=Pa.round(5).tolist(), p_shuffled=Ps.round(5).tolist(), library=np.asarray(T).round(5).tolist(), random_order=np.random.default_rng(st["seed"] + 7).permutation(n).tolist(),
                    created=time.strftime("%Y-%m-%d %H:%M"))
        atomic(E1 / st["sid"] / "pool.json", body); print("pool", st["sid"], n, flush=True)
    finally:
        lab.close()


def branches(st, role):
    d = E1 / st["sid"]; pf = d / "pool.json"; t0 = time.time()
    while not pf.exists() and time.time() - t0 < 1800:
        time.sleep(15)
    P = json.loads(pf.read_text()); tool = st["tool_b"] if role == "B" else st["tool_s"]; bf = d / f"branches_{role}.json"; tf = d / f"traj_{role}.npz"
    done = json.loads(bf.read_text()) if bf.exists() else dict(sid=st["sid"], role=role, tool=tool, branches=[], complete=False)
    if done.get("complete"):
        return
    logs = {}
    if tf.exists():
        z = np.load(tf); keys = sorted({k.split("/")[0] for k in z.files}, key=int)
        logs = {int(j): dict(qpos=z[f"{j}/qpos"], p=z[f"{j}/p"], q=z[f"{j}/q"], F=[{"robot": (None if np.isnan(r[0]) else r.tolist()), "step": (None if np.isnan(s[0]) else s.tolist())} for r, s in zip(z[f"{j}/F_robot"], z[f"{j}/F_step"])]) for j in keys}
    lab = Lab(st, tool).open(); done["start_ok"] = lab.start_ok; done["m"] = dict(p=np.asarray(lab.m["p"]).tolist(), q=np.asarray(lab.m["q"]).tolist())
    try:
        for j in range(len(done["branches"]), len(P["thetas"])):
            rec, lg = lab.branch(P["thetas"][j]); rec["j"] = j; done["branches"].append(rec)
            if lg is not None:
                logs[j] = lg
            if (j + 1) % 20 == 0 or j + 1 == len(P["thetas"]):
                save_traj(tf, logs); done["complete"] = j + 1 == len(P["thetas"]); atomic(bf, done); print(st["sid"], role, j + 1, flush=True)
    finally:
        lab.close()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sid", nargs="+", required=True); ap.add_argument("--role", required=True, choices=["pool", "B", "S"]); ap.add_argument("--n", type=int, default=150); a = ap.parse_args()
    S = {s["sid"]: s for s in D["states"]}
    for sid in a.sid:
        (E1 / sid).mkdir(parents=True, exist_ok=True)
        if a.role == "pool":
            if not (E1 / sid / "pool.json").exists():
                pool(S[sid], a.n)
        else:
            branches(S[sid], a.role)


if __name__ == "__main__":
    main()
