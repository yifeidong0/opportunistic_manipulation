"""Build (once) the CoACD tool decompositions the Phase 3.11 common scene uses (physical_tool.tool_assets(asset, 'coacd', 0.04)) for every
loadable library tool, sequentially in one process (avoids concurrent first-use writes of the same cache file), and record piece counts and
hashes in results/phase_3_11/audit/tooldecomp311.json.
  PYTHONPATH=src python scripts/v311/tooldecomp311.py"""
import hashlib, json, os, sys, time
from pathlib import Path

sys.path.insert(0, "src")
from opportunistic_play.envs.physical_tool import tool_assets


def main():
    inv = json.loads(Path("docs/cross_effector_wm_3_11/INVENTORY_311.json").read_text()); rows = []
    for tid, r in inv["tools"].items():
        if r["status"] != "ok":
            continue
        t0 = time.time(); A = tool_assets(r["asset"], "coacd", 0.04); col = Path(A["collision"])
        import trimesh
        n = len(trimesh.load(col, force="mesh", process=False).split(only_watertight=False)); rows.append(dict(tool=tid, collision=str(col), pieces=n, sha=hashlib.sha256(col.read_bytes()).hexdigest()[:16], build_s=round(time.time() - t0, 1))); print(rows[-1], flush=True)
    out = Path("results/phase_3_11/audit/tooldecomp311.json"); tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), threshold=0.04, max_convex_hull=16, rows=rows), indent=1)); os.replace(tmp, out)


if __name__ == "__main__":
    main()
