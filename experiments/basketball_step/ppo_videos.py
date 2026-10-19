"""Pick best / typical / failed held-out seeds from a run's final evaluation and print policy_video commands."""
import json, sys
from pathlib import Path
from aggregate import final_eval
run, cond, tag = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
ev, _ = final_eval(run)
per = sorted(ev["per_env"], key=lambda r: (r["outcome"] == "success", r["peak_h"], r["ret"]))
picks = {"best": per[-1], "typical": per[len(per) // 2], "failed": per[0]}
for k, r in picks.items():
    print(f"python policy_video.py --condition {cond} --ckpt {run}/checkpoints/final.pt --seed {r['seed']} --backend gpu "
          f"--tag '{tag} ({k}, held-out eval)' --out {run}/videos/{k}_seed{r['seed']}.mp4")
