"""Phase 3.11 play documentary / graph-growth replay: scripts/v310/playvid310.py (one context's chronological play replayed from its recorded
branch shards at 1.0x, previously visited states as scan-outline ghosts; nothing staged or re-simulated) in the Phase 3.11 common scene
(finite table with its reachable edge installed before the scene is built). Used per collector arm on the SAME context; the four videos are
then tiled 2 x 2 and cut at the same charged-tick budget (matched interactions).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v311/playvid311.py --ctx results/phase_3_11/play/s0/G2/<ctx> --out <mp4> [--max-ticks 3000]"""
import runpy, sys
from pathlib import Path

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v310"); sys.path.insert(0, "scripts/v38")
from opportunistic_play.phase311 import scene311
scene311.install()

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "v310" / "playvid310.py"), run_name="__main__")
