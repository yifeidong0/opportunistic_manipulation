"""Re-verify a planned (GPU) plan on CPU PhysX held-out starts (sim-to-sim check). Prints success / median error / max force.
  python scripts/dexcanvas/cpu_heldout.py <run_dir> <method> [--n 32] [--workers 8]"""
import argparse, json, numpy as np
from pathlib import Path
from bdex.contact_redistribution.sim_pool import PoolSim
from bdex.envs.cube_contact_transfer import load_config
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("method"); ap.add_argument("--n", type=int, default=32); ap.add_argument("--workers", type=int, default=8); ap.add_argument("--steps", type=int, default=None, help="horizon override (default: the run's budget)"); ap.add_argument("--suffix", default="")
    a = ap.parse_args(); run = Path(a.run); d = json.loads((run / "plans.json").read_text()); r = d["methods"][a.method]
    kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"]); 
    if d.get("goal"): kw["goal"] = d["goal"]
    cfg = load_config(); seeds = list(range(cfg["eval"]["heldout_seeds_start"], cfg["eval"]["heldout_seeds_start"] + a.n))
    sim = PoolSim(kw, a.n, workers=a.workers, steps=a.steps or d["budget"]["steps"])
    P = np.repeat(np.array(r["P"], np.float32)[None], a.n, 0)
    m, _ = sim.rollout(P, seeds); sim.close()
    out = dict(run=str(run), method=a.method, backend="physx_cpu", n=a.n, success_rate=float(m["success"].mean()), yaw_err_median=float(np.median(m["yaw_err_deg"])),
               fail_rate=float(m["fail"].mean()), max_f_robot=float(m["max_f_robot"].max()), gpu_success=r["heldout"]["success_rate"], steps=a.steps or d["budget"]["steps"], still=float(m["still"].mean()))
    print(json.dumps(out)); (run / f"cpu_heldout_{a.method}{a.suffix}.json").write_text(json.dumps(out, indent=1))
