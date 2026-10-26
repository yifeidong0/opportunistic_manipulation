"""Local perturbation robustness of a stored plan on CPU PhysX held-out starts: contact point +-2 mm, friction -+0.1, solver iterations x2.
Reports the success rate per condition and the fraction of conditions that keep the nominal success (plan-level robustness).
  python scripts/contact_redistribution/perturb_check.py <run_dir> <method> [--n 16] [--workers 8]
"""
import argparse, copy, json
from pathlib import Path

import numpy as np

from bdex.contact_redistribution.contacts import FACE_N, FACE_T
from bdex.contact_redistribution.sim_pool import PoolSim
from bdex.envs.cube_contact_transfer import load_config


def shifted(P, dims, dmm):
    """Move every phase's contact point by dmm (m) along the face's two tangents (s and h) — the same world shift for every face."""
    P = np.array(P, np.float64); half = np.array(dims) / 2
    for k in range(len(P)):
        f = int(P[k, 0])
        if f >= 6:
            continue
        n = FACE_N[f]; t1 = FACE_T[f]; t2 = np.cross(n, t1)
        a1 = float(half @ np.abs(t1)); a2 = float(half @ np.abs(t2))
        P[k, 1] = np.clip(P[k, 1] + dmm / a1, -1, 1); P[k, 2] = np.clip(P[k, 2] + dmm / (2 * a2), 0, 1)
    return P.astype(np.float32)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("method"); ap.add_argument("--n", type=int, default=16); ap.add_argument("--workers", type=int, default=8); ap.add_argument("--compliance", action="store_true", help="add softer-arm conditions (diagnostic for D)")
    a = ap.parse_args(); run = Path(a.run); d = json.loads((run / "plans.json").read_text()); r = d["methods"][a.method]
    base_kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"]); base_kw.update({"goal": d["goal"]} if d.get("goal") else {})
    cfg = load_config(); dims = [cfg["cuboids"][d["cuboid"]][k] for k in "LWH"]
    seeds = list(range(cfg["eval"]["heldout_seeds_start"], cfg["eval"]["heldout_seeds_start"] + a.n)); P0 = np.array(r["P"], np.float32)

    def cfg_with(**mods):
        c = copy.deepcopy(cfg)
        for k, v in mods.items():
            if k == "mu":
                cub = c["cuboids"][d["cuboid"]]; ratio = cub["dynamic_friction"] / cub["static_friction"]
                cub["static_friction"] = max(0.05, cub["static_friction"] + v); cub["dynamic_friction"] = cub["static_friction"] * ratio
            elif k == "iters":
                c["sim"]["solver_position_iterations"] = int(c["sim"]["solver_position_iterations"] * v)
            elif k == "stiff":                       # compliant loading diagnostic: scale the arm PD gains used for orientation goals
                comp = c["robot"].get("compliant", {}); comp["stiffness"] = float(comp.get("stiffness", 1000.0)) * v; comp["damping"] = float(comp.get("damping", 100.0)) * v ** 0.5; c["robot"]["compliant"] = comp
        return c
    conds = [("nominal", P0, None), ("contact +2 mm", shifted(P0, dims, 0.002), None), ("contact -2 mm", shifted(P0, dims, -0.002), None),
             ("friction -0.1", P0, cfg_with(mu=-0.1)), ("friction +0.1", P0, cfg_with(mu=+0.1)), ("solver iterations x2", P0, cfg_with(iters=2))]
    if a.compliance:
        conds += [("stiffness x0.5", P0, cfg_with(stiff=0.5)), ("stiffness x0.5, contact +2 mm", shifted(P0, dims, 0.002), cfg_with(stiff=0.5)), ("stiffness x0.5, contact -2 mm", shifted(P0, dims, -0.002), cfg_with(stiff=0.5)),
                  ("stiffness x0.25", P0, cfg_with(stiff=0.25)), ("stiffness x0.25, contact +2 mm", shifted(P0, dims, 0.002), cfg_with(stiff=0.25)), ("stiffness x0.25, contact -2 mm", shifted(P0, dims, -0.002), cfg_with(stiff=0.25))]
    out = {}
    for name, P, c in conds:
        kw = dict(base_kw); kw.update({"config": c} if c is not None else {})
        sim = PoolSim(kw, a.n, workers=a.workers, steps=d["budget"]["steps"])
        m, _ = sim.rollout(np.repeat(P[None], a.n, 0), seeds); sim.close()
        out[name] = dict(success=float(m["success"].mean()), err_median=float(np.median(m["yaw_err_deg"])), max_f=float(m["max_f_robot"].max()))
        print("%-22s success %.2f  err median %5.1f  max F %5.1f" % (name, out[name]["success"], out[name]["err_median"], out[name]["max_f"]), flush=True)
    nom = out["nominal"]["success"]; kept = [k for k, v in out.items() if k != "nominal" and v["success"] >= 0.5 * nom and (nom == 0 or v["success"] > 0)]
    res = dict(run=str(run), method=a.method, n=a.n, conditions=out, kept=kept, kept_frac=len(kept) / (len(out) - 1))
    import os
    tag = ("_compliance" if a.compliance else "") + ("_pf%s" % os.environ["BDEX_PRESS_FORCE"] if os.environ.get("BDEX_PRESS_FORCE") else "")
    (run / f"perturb_{a.method}{tag}.json").write_text(json.dumps(res, indent=1)); print(json.dumps(dict(kept=kept, kept_frac=res["kept_frac"])))


if __name__ == "__main__":
    main()
