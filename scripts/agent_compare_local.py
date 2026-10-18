"""Step 3 (opman env): validate local-LLM outputs into StageSpecs and compare with the oracle specs.
  python scripts/agent_compare_local.py results/agent/local_Qwen2.5-7B-Instruct.jsonl -> results/agent/compare_<name>.json"""
import json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.agent.stagespec_agent import compare, to_stagespecs  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402
from bdex.stages.oracle import oracle_specs, scene_entities  # noqa: E402
from bdex.stages.schema import validate  # noqa: E402

f = Path(sys.argv[1])
res, agg = [], defaultdict(lambda: defaultdict(list))
for l in f.read_text().splitlines():
    r = json.loads(l)
    spec = TASKS[r["task"]][0](r["seed"])
    row = dict(task=r["task"], seed=r["seed"], parsed=r["output"] is not None, error=r["error"], repaired=r["repaired"])
    if r["output"] is not None:
        try:
            specs = to_stagespecs(r["task"], r["output"])
            diags = [d for s in specs for d in validate(s, scene_entities(spec))]
            c = compare(specs, oracle_specs(spec))
            row.update(valid=not diags, diagnostics=diags[:6], compare=c)
        except Exception as e:  # malformed field types
            row.update(valid=False, diagnostics=[f"conversion error: {e}"])
    res.append(row)
    A = agg[r["task"]]
    A["parsed"].append(row["parsed"])
    A["valid"].append(row.get("valid", False))
    if "compare" in row:
        c = row["compare"]
        A["same_count"].append(c["same_count"])
        A["goal_type_match"] += [s["goal_type_match"] for s in c["stages"]]
        A["engagement_match"] += [s["engagement_match"] for s in c["stages"]]
        A["normal_err"] += [s["normal_angle_err_deg"] for s in c["stages"]]
summary = {t: {k: (float(np.mean(v)) if v else None) for k, v in A.items()} | {"n": len(A["parsed"])} for t, A in agg.items()}
out = f.parent / f"compare_{f.stem.replace('local_', '')}.json"
out.write_text(json.dumps(dict(summary=summary, rows=res), indent=1, default=float))
for t, v in summary.items():
    print(t, {k: (round(x, 2) if isinstance(x, float) else x) for k, x in v.items()})
