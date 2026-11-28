"""Phase 5.7 item 4: failure details of the O_geo trials (no simulation). For each failed trial: goal planar target, start and final COM (last
logged state of root_XXX_log.npz + R com_b from the manifest), final COM distance to the rail centre line (x = 0.09), whether the final COM lies
beyond the rail (x > 0.095), decisions without a valid candidate and reachability rejects.
  PYTHONPATH=src python scripts/v57/geofail57.py [results/phase_5_7/eval/geo] > results/phase_5_7/analysis/geo57_failures.txt"""
import glob, json, sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

root = sys.argv[1] if len(sys.argv) > 1 else "results/phase_5_7/eval/geo"
for f in sorted(glob.glob(f"{root}/*/*/O_geo/root_2[0-9][0-9].json")):
    r = json.loads(Path(f).read_text())
    if r.get("success") or r.get("status") != "DONE":
        continue
    man = json.loads((Path(f).parent / "manifest.json").read_text()); com_b = np.asarray(man["com_b"], float); out = dict(trial=f"{Path(f).parts[-4]}/{r['task']}/{r['root']}", goal_kind=r["goal"]["kind"], needs_face=r["goal"]["needs_face"],
                                                                                                                     goal_xy=np.round(r["goal"]["xy"], 3).tolist(), start_com=np.round(r["start"]["com"][:2], 3).tolist())
    lg = Path(f).with_name(Path(f).stem + "_log.npz")
    if lg.exists():
        L = np.load(lg, allow_pickle=True); q = L["cube_q"][-1]; c = L["cube_p"][-1] + R.from_quat([q[1], q[2], q[3], q[0]]).apply(com_b)
        out.update(final_com=np.round(c[:2], 3).tolist(), final_minus_goal_cm=np.round(100 * (c[:2] - np.asarray(r["goal"]["xy"])), 1).tolist(), final_beyond_rail=bool(c[0] > 0.095), goal_beyond_rail=bool(r["goal"]["xy"][0] > 0.095))
    decs = r["decisions"]; out.update(no_valid=sum(1 for d in decs if d.get("why") == "no_valid_candidate"), kin_rejects=sum(1 for d in decs for c_ in d.get("cands", []) if c_.get("why") == "kin_pre"),
                                      valid_per_dec=round(float(np.mean([d.get("counts", {}).get("valid", 0) for d in decs])), 1) if decs else None, termination=r.get("termination"), final=r.get("final"))
    print(json.dumps(out, default=str))
