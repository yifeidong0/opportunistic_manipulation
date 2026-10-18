"""Run the language-model stage decomposition on benchmark scenes and compare with the oracle specs (H4).
Needs Anthropic credentials (ANTHROPIC_API_KEY or `ant auth login`); costs money. Outputs are cached, so re-runs
are free and reproducible.

  python scripts/run_agent_stagespecs.py --tasks slot_extract_align recessed_dial_slide --seeds 0 1 2
-> results/agent/specs.jsonl (cache) and results/agent/compare.json
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bdex.agent.stagespec_agent import compare, decompose  # noqa: E402
from bdex.envs.tasks import TASKS  # noqa: E402
from bdex.stages.oracle import oracle_specs  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--tasks", nargs="+", default=list(TASKS))
ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
a = ap.parse_args()
import anthropic  # noqa: E402

client = anthropic.Anthropic()
cache = Path("results/agent/specs.jsonl")
out = []
for task in a.tasks:
    for seed in a.seeds:
        spec = TASKS[task][0](seed)
        specs, diags, rec = decompose(spec, client, cache)
        c = compare(specs, oracle_specs(spec))
        out.append(dict(task=task, seed=seed, diagnostics=diags, compare=c))
        print(task, seed, "valid" if not diags else diags, c, flush=True)
Path("results/agent/compare.json").write_text(json.dumps(out, indent=1))
