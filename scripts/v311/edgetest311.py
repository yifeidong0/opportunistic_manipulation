"""Direct diagnostic of the edge flip v5 executor (phase311/edge311) on smoke-cell start states: every eflip5 proposal at the settled start
is executed closed-loop from the saved state (exec311.run_prim_full, 800-tick cap); prints entry result, endpoint, events (alignment arcs,
pushes, lift), the resting face before / after, overhang and whether the object was lost. Output results/phase_3_11/edge/edgetest311_<tag>.json.
  PYTHONPATH=src OMP_NUM_THREADS=1 OPLAY_OBJ_COLLISION=decomp python scripts/v311/edgetest311.py --cells s311_0_10_0 s311_1_00_1 --tag t1"""
import argparse, json, os, sys, time
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v311")
import coverage311 as C
from opportunistic_play.phase311 import scene311 as S
from opportunistic_play.phase311.edge311 import propose_eflip5
from opportunistic_play.phase311.exec311 import run_prim_full


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cells", nargs="+", required=True); ap.add_argument("--manifest", default="docs/cross_effector_wm_3_11/SMOKE311_manifest.json"); ap.add_argument("--tag", default="t1"); ap.add_argument("--yfrac", default=""); a = ap.parse_args(); YF = [float(x) for x in a.yfrac.split(",")] if a.yfrac else [None]
    man = json.loads(Path(a.manifest).read_text()); cells = {c["id"]: c for p in man["pairs"] for c in p["cells"]}; out = []
    for cid in a.cells:
        c = cells[cid]; sc = C.cell_scene(c, man); env, u, info = S.make(sc)
        try:
            m, g, obj, bx = S.bodies(sc, u); saved = u.get_state_dict(); f0 = obj.pose_bin(R.from_quat(np.roll(np.asarray(m["q"], float), -1)))[0]; rng = np.random.default_rng(0)
            props = propose_eflip5(m, g, obj, bx, rng)
            print(cid, c["asset"][:20], c["region"], "start face", f0, "props", len(props), [round(p["ext_aligned_m"], 3) for p in props], flush=True)
            for uu0 in props:
              for yf in YF:
                uu = dict(uu0, y_frac=yf) if yf is not None else uu0
                t0 = time.time(); r, _, st = run_prim_full(env, u, g, obj, bx, uu, saved, log=False, max_ticks=800); q2 = r.get("graph", {}).get("q2"); p2 = r.get("graph", {}).get("p2")
                f2 = obj.pose_bin(R.from_quat(np.roll(np.asarray(q2, float), -1)))[0] if q2 else None; lost = bool(p2 and (p2[2] < -0.03 or abs(p2[1]) > 0.42))
                row = dict(cell=cid, side_b=np.round(uu["side_b"], 3).tolist(), ext=uu["ext_aligned_m"], y_frac=uu.get("y_frac"), endpoint=r["endpoint"], reason=r["reason"], charged=r.get("charged"), face0=int(f0), face2=f2, lost=lost or r["endpoint"] == "safety", theta_max=r.get("theta_max_deg"), events=r.get("events", [])[:40], wall=round(time.time() - t0, 1)); out.append(row)
                print("   ", "yf", uu.get("y_frac"), row["endpoint"], row["reason"], "face", f0, "->", f2, "lost", row["lost"], "theta_max", round(row["theta_max"] or 0), "ticks", row["charged"], "|", " ".join(e.split(":", 1)[1] if ":" in e else e for e in row["events"][-6:]), flush=True)
        finally:
            env.close()
    o = Path("results/phase_3_11/edge") / f"edgetest311_{a.tag}.json"; o.parent.mkdir(parents=True, exist_ok=True); tmp = o.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, o)


if __name__ == "__main__":
    main()
