"""Re-record the replay clips of every method of a run INSIDE a 32-env GPU batch (the evaluation condition: GPU PhysX results depend on
the batch size), showing the first held-out start the plan succeeded on. Rewrites plans.json video entries.
  python scripts/contact_redistribution/rerecord_videos.py <run_dir> [<run_dir> ...]"""
import json, sys
from pathlib import Path
import numpy as np, torch
from bdex.contact_redistribution.executor import PlanRunner
from bdex.contact_redistribution.video import frame, label, write_mp4
from bdex.envs.cube_contact_transfer import CFG_DIR, load_config, make_env
cfg = load_config(); s0 = cfg["eval"]["heldout_seeds_start"]; N = 32
fg = json.loads((CFG_DIR / "finger_geometry.json").read_text())
for run in sys.argv[1:]:
    run = Path(run); d = json.loads((run / "plans.json").read_text())
    kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"])
    if d.get("goal"): kw["goal"] = d["goal"]
    env = make_env(N, "physx_cuda", render=True, **kw); u = env.unwrapped
    runner = PlanRunner(env, u.dims, fg)
    for m, r in d["methods"].items():
        pf = run / f"{m}_{r['best_graph'].replace('+', '_')}.json"
        pe = json.loads(pf.read_text())["measured"]["per_env"].get("success", [])
        ok = [i for i, s_ in enumerate(pe) if s_]; idx = ok[0] if ok else 0; seed = s0 + idx
        env.reset(seed=list(range(s0, s0 + N))); runner.set_plans(torch.as_tensor(np.repeat(np.array(r["P"], np.float32)[None], N, 0)))
        frames = []; info = None
        for t in range(d["budget"]["steps"]):
            obs, rew, term, trunc, info, a = runner.step()
            if t % 2 == 0:
                frames.append(label(frame(env, idx), [f"{m} / {r['best_graph']} / {d['cuboid']} {d['effector']} {d['wall']}",
                                                      f"t={t/20:.1f}s phase={int(runner.phase[idx])} err={float(info['yaw_err_deg'][idx]):.1f} deg f_robot={float(info['f_robot'][idx]):.1f}N",
                                                      f"success={bool(info['success'][idx])} fail={bool(info['fail'][idx])} (GPU 32-env batch, seed {seed})"]))
        (run / "videos").mkdir(exist_ok=True)
        write_mp4(run / "videos" / f"{m}.mp4", frames, fps=10)
        r["video"] = dict(path=str(run / "videos" / f"{m}.mp4"), seed=seed, backend="physx_cuda_batch32", success=bool(info["success"][idx]),
                          yaw_err_deg=float(info["yaw_err_deg"][idx]), fail=bool(info["fail"][idx]))
        print(run.name, m, seed, r["video"], flush=True)
    env.close()
    (run / "plans.json").write_text(json.dumps(d, indent=1))
