"""Phase 5.8 Gate A closed-loop smoke checks per arm (EXECUTION_58 Gate A pass / fail items), from the trial records of a suite:
  * prediction vs execution: for every executed decision, the selected candidate's predicted goal rotation error / planar position error after
    the primitive (cand.wm.rot / pos, the controller's own cost inputs) against the measured values after execution (J_after); median absolute
    difference and the fraction of decisions with a rotation difference > 45 deg (a frame or unit error would show up as a large systematic gap);
  * predictor latency per decision (mean / max over trials, CPU, one thread), decisions and ticks per trial;
  * hybrid arms: fraction of candidates gated by the L1 contact-viability gate and fraction of decisions where every candidate was gated
    (results/phase_5_8/gates/<tag>_*.jsonl).
  python3 scripts/v58/smokechk58.py smoke58   -> results/phase_5_8/analysis/smokechk_<suite>.json"""
import glob, json, os, sys
from pathlib import Path

import numpy as np

suite = sys.argv[1]; BASE = Path({"smoke58": "results/phase_5_8/eval/smoke58", "conf58": "results/phase_5_8/eval/conf58"}[suite]); out = {}
tags = sorted({p.name for p in BASE.glob("*/*") if p.is_dir()})
for tag in tags:
    dr, dp, lat_m, lat_x, ndec, nt = [], [], [], [], [], []
    for f in sorted(BASE.glob(f"*/{tag}/root_*.json")):
        d = json.loads(f.read_text()); ndec.append(d.get("n_decisions", len(d["decisions"]))); nt.append(d.get("ticks", 0))
        if d.get("latency_s") and d["latency_s"].get("mean") is not None:
            lat_m.append(d["latency_s"]["mean"]); lat_x.append(d["latency_s"]["max"])
        for dec in d["decisions"]:
            s = dec.get("selected")
            if s is None or not isinstance(dec.get("J_after"), dict) or dec["J_after"].get("rot") is None:
                continue
            w = dec["cands"][s].get("wm") or {}
            if w.get("rot") is not None:
                dr.append(abs(w["rot"] - dec["J_after"]["rot"]))
            if w.get("pos") is not None and dec["J_after"].get("pos_cm") is not None:
                dp.append(abs(w["pos"] - dec["J_after"]["pos_cm"]))
    g = [json.loads(l) for p in glob.glob(f"results/phase_5_8/gates/{tag}_*.jsonl") for l in open(p) if l.strip()]
    out[tag] = dict(n_trials=len(ndec), n_decisions_scored=len(dr), rot_absdiff_deg_median=float(np.median(dr)) if dr else None, rot_absdiff_gt45_frac=float(np.mean(np.array(dr) > 45)) if dr else None,
                    pos_absdiff_cm_median=float(np.median(dp)) if dp else None, latency_s_mean=float(np.mean(lat_m)) if lat_m else None, latency_s_max=float(np.max(lat_x)) if lat_x else None,
                    decisions_mean=float(np.mean(ndec)) if ndec else None, ticks_mean=float(np.mean(nt)) if nt else None,
                    gate=dict(calls=len(g), gated_frac=float(sum(x["gated"] for x in g) / max(1, sum(x["K"] for x in g))), all_gated_frac=float(np.mean([x["all_gated"] for x in g]))) if g else None)
p = Path(f"results/phase_5_8/analysis/smokechk_{suite}.json"); tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(out, indent=1)); os.replace(tmp, p)
for k, v in out.items():
    print(k, json.dumps({a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()}))
