"""Append a timestamped line (real clock) to docs/cross_effector_wm_3_4/RUN_LOG_34.md atomically.  python3 scripts/v34/log34.py "text" """
import os, sys, time
from pathlib import Path
p = Path(__file__).resolve().parents[2] / "docs/cross_effector_wm_3_4/RUN_LOG_34.md"; s = p.read_text() + f"- {time.strftime('%H:%M')} {sys.argv[1]}\n"; tmp = p.with_suffix(".tmp"); tmp.write_text(s); os.replace(tmp, p); print(s.splitlines()[-1][:120])
