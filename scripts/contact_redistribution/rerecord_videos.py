"""Re-record the replay clips of every method of a run on the GPU backend, on the first held-out start the plan succeeded on.
  python scripts/contact_redistribution/rerecord_videos.py <run_dir> [<run_dir> ...]"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from plan_and_rollout import record_video
from bdex.envs.cube_contact_transfer import load_config
cfg = load_config(); s0 = cfg["eval"]["heldout_seeds_start"]
for run in sys.argv[1:]:
    run = Path(run); d = json.loads((run / "plans.json").read_text())
    kw = dict(cuboid=d["cuboid"], effector=d["effector"], wall=d["wall"])
    if d.get("goal"): kw["goal"] = d["goal"]
    for m, r in d["methods"].items():
        pf = run / f"{m}_{r['best_graph'].replace('+', '_')}.json"
        pe = json.loads(pf.read_text())["measured"]["per_env"].get("success", [])
        ok = [i for i, s_ in enumerate(pe) if s_]; seed = s0 + (ok[0] if ok else 0)
        v = record_video(kw, np.array(r["P"], np.float32), seed, run / "videos" / f"{m}.mp4", f"{m} / {r['best_graph']} / {d['cuboid']} {d['effector']} {d['wall']}", steps=d["budget"]["steps"], backend="physx_cuda")
        r["video"] = dict(path=str(run / "videos" / f"{m}.mp4"), seed=seed, backend="physx_cuda", **v); print(run.name, m, seed, v, flush=True)
    (run / "plans.json").write_text(json.dumps(d, indent=1))
