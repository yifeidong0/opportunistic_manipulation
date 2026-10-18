"""Step 1 (opman env): dump name-free scene descriptions for the local-LLM StageSpec agent.
  python scripts/agent_dump_scenes.py --seeds 0 1 2 3 4 -> results/agent/scenes.jsonl"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.agent.stagespec_agent import SCHEMA, SYSTEM, scene_description  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
ap.add_argument("--tasks", nargs="+", default=["slot_extract_align", "recessed_dial_slide", "edge_lift_seat", "couch_phone", "shelf_tablet",
                                                  "coin_lock"])
a = ap.parse_args()
out = Path("results/agent/scenes.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w") as f:
    for t in a.tasks:
        for s in a.seeds:
            f.write(json.dumps(dict(task=t, seed=s, system=SYSTEM, schema=SCHEMA,
                                    description=scene_description(TASKS[t][0](s)))) + "\n")
print("wrote", out)
