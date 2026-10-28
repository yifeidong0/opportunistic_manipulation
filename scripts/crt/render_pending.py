"""Render the demo clips summarize.py selects (results/crt/demo_runs.json) that have no clip yet, one after another.
  python scripts/crt/summarize.py && python scripts/crt/render_pending.py
"""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main():
    sel = json.loads((REPO / "results" / "crt" / "demo_runs.json").read_text())
    for task, runs in sel.items():
        for r in runs:
            name = f"{r['arm']}_s{r['seed']}"
            clip = REPO / "results" / "crt" / "media" / f"{task}__{r['student']}__{name}.mp4"
            run = REPO / "results" / "crt" / "runs" / task / r["student"] / name
            meta = clip.with_suffix(".json")
            if clip.exists() and clip.stat().st_mtime > (run / "best.json").stat().st_mtime and meta.exists() and json.loads(meta.read_text()).get("overlay", 1) >= 2:
                continue
            print("render", run, flush=True)
            multi = "stages" in json.loads((run / "best.json").read_text())        # a toolbox run: tool changes between stages
            subprocess.run([sys.executable, str(REPO / "scripts" / "crt" / ("render_toolchange.py" if multi else "render_student.py")), str(run)], check=False)


if __name__ == "__main__":
    main()
