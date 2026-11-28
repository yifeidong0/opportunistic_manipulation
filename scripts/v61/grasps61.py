"""Phase 6.1 grasp screen (EXECUTION_61 §2.2, DECISIONS_61 D2): copy of scripts/v32/grasps32_screen.py with two changes:
(1) the tool prior comes from src/opportunistic_play/configs/phase32_tools.yaml when the tool is there, otherwise from the generic rule of
scripts/v35/catalog35.prior_of (no conventional working end); (2) output to results/phase_6_1/grasps/<asset>. Method: sampling-based grasp
synthesis + physics stability evaluation in the spirit of ACRONYM (Eppner, Mousavian, Fox, ICRA 2021): 1 600 geometric proposals -> geometric
screens -> stratified pick -> simulated acquire, hold, transport (shake) and load tests (scripts/v31/grasps31_screen.physical_screen).
  OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v61/grasps61.py --tool ycb:013_apple"""

import argparse, json, sys, time
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v31")
from grasps31_screen import physical_screen, atomic_json
from opportunistic_play.envs.physical_tool import make_phys_env
from opportunistic_play.grasps32.proposals import FAMILIES, propose, stratified_pick

CFG = yaml.safe_load(open("src/opportunistic_play/configs/phase32_tools.yaml"))
sys.path.insert(0, "scripts/v35")
from catalog35 import prior_of


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--n", type=int, default=1600); ap.add_argument("--keep", type=int, default=96); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", default="results/phase_6_1/grasps"); a = ap.parse_args()
    prior = CFG["tools"].get(a.tool) or prior_of(a.tool.split(":")[1]); out = Path(a.out) / a.tool.split(":")[1]; out.mkdir(parents=True, exist_ok=True)
    env = make_phys_env(a.tool, tool_collision=prior["collision"]); u = env.unwrapped; env.reset(seed=a.seed); V = u.tool_info["V_mesh"]
    props, reg = propose(V, prior, n=a.n, seed=a.seed); feas = [p for p in props if p["ok"]]; picked = stratified_pick(props, k=a.keep, seed=a.seed)
    funnel = dict(tool=a.tool, prior=prior, n_proposed=len(props), n_geometry_feasible=len(feas), reject_reasons=dict(Counter(r for p in props for r in p["reasons"])), by_family_proposed=dict(Counter(p["family"] for p in props)),
                  by_family_feasible=dict(Counter(p["family"] for p in feas)), n_picked=len(picked), by_family_picked=dict(Counter(p["family"] for p in picked)), tool_mass_kg=float(u.tool_mass), length_m=float(reg["length"]), axis=reg["axis"].tolist(), collision=prior["collision"])
    atomic_json(dict(funnel=funnel, proposals=props, regions={k: (list(v) if isinstance(v, tuple) else v) for k, v in reg.items() if k != "t"}), out / "proposals.json"); print("funnel", {k: v for k, v in funnel.items() if k not in ("prior", "axis")}, flush=True)
    for i, p in enumerate(picked):
        f = out / f"cand_{i:03d}.json"
        if f.exists():
            continue
        F = FAMILIES[p["family"]]; reg_s = dict(reg); reg_s["working"] = reg[F["expose"][0]]                       # loads act on the exposed end (the handle end for head grasps)
        t0 = time.time(); env.reset(seed=a.seed + i); rec = dict(id=i, proposal=p, tool=a.tool, family=p["family"], affordance=p["affordance"])
        try:
            rec.update(physical_screen(u, V, reg_s, np.asarray(p["T_GT"]), prior))
        except Exception as e:                                                                                       # a crashed screen is recorded as a failure with its reason (counted)
            rec.update(ok_acquire=False, error=repr(e)[:300])
        rec["seconds"] = round(time.time() - t0, 1); atomic_json(rec, f)
        print(f"cand {i:03d} {p['family']:8s} f={p['station_frac']:.2f} roll={np.degrees(p['roll']):+.0f} acq={rec['ok_acquire']} stable={rec.get('stable')} worst={rec.get('transport_worst_mm_deg')} loadN>={rec.get('load_capacity_at_least_N')} {rec['seconds']}s", flush=True)
    recs = [json.loads(f.read_text()) for f in sorted(out.glob("cand_*.json"))]
    funnel.update(n_screened=len(recs), n_acquired=sum(bool(r.get("ok_acquire")) for r in recs), n_transport_ok=sum(bool(r.get("transport_ok")) for r in recs), n_stable=sum(bool(r.get("stable")) for r in recs), stable_by_family=dict(Counter(r["family"] for r in recs if r.get("stable"))), acquired_by_family=dict(Counter(r["family"] for r in recs if r.get("ok_acquire"))))
    atomic_json(funnel, out / "funnel.json"); print("done", {k: funnel[k] for k in ("n_proposed", "n_geometry_feasible", "n_picked", "n_screened", "n_acquired", "n_stable", "stable_by_family")}, flush=True); env.close()


if __name__ == "__main__":
    main()
