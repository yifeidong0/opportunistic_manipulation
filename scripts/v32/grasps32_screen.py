"""Phase 3.2 grasp funnel for one tool (affordance-explicit families, src/opportunistic_play/grasps32/proposals.py): 1,600 proposals -> geometric
screens -> 96 stratified -> physical screen of Phase 3.1 (acquire, hold 1 s, five transport stages, 1 / 2 / 5 N loads at the EXPOSED end, 0.05-0.2 N m
torques about the tool axis, release), with the corrected servo. Records results/phase_3_2/grasps/<asset>/cand_<i>.json (atomic, resumable), funnel.json.
  OPLAY_SPLIT=... PYTHONPATH=src python scripts/v32/grasps32_screen.py --tool ycb:031_spoon [--n 1600 --keep 96]"""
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


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tool", required=True); ap.add_argument("--n", type=int, default=1600); ap.add_argument("--keep", type=int, default=96); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--out", default="results/phase_3_2/grasps"); a = ap.parse_args()
    prior = CFG["tools"][a.tool]; out = Path(a.out) / a.tool.split(":")[1]; out.mkdir(parents=True, exist_ok=True)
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
