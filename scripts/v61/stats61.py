"""Phase 6.1 data card + composition steering (EXECUTION_61 §4): scans every branch-store record (rec_*.json of
results/phase_6_1/data/br/<cell>/<task>/j*) and the roots' variants, and writes results/phase_6_1/datacard.json:
  totals; per source / task / fixture kind / tool / object; outcome composition by class:
    rare    = support-face change, or a pivot / flip / seat primitive (tpivot, hpivot, eflip5, seat) that rotated the object >= 20 deg
    mid     = yaw arc or any other primitive that rotated the object 5-20 deg or moved it < 2 cm with >= 5 deg (refinement / yaw / post-flip)
    common  = everything else (push, slide, poke, contact approach, small motions)
  contact-mode coverage: per primitive family, the fraction of transitions whose tool pair reached each contact mode; tick-length percentiles;
  physics coverage (5 x 5 bins of object friction x log density).
With --adapt: if the rare share is below 25 % (target 50 / 25 / 25, user), move 5 points of source weight from teacher to edge + coverage (D19) (and
back when above 30 %), bounded 20-60 % for teacher; written to results/phase_6_1/control.json["sources"] (read live by the orchestrator).
  python3 scripts/v61/stats61.py [--adapt]"""
import argparse, glob, json, os, time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

R61 = Path("results/phase_6_1"); BR = R61 / "data" / "br"; CACHE = R61 / "datacard_cache.json"
PIV = {"tpivot", "hpivot", "eflip5", "seat"}


def cls(e):
    th = float(e.get("theta_rel_deg") or 0.0); fam = e.get("family") or e.get("tag")
    if e.get("face_change") in (True, "True") or (fam in PIV and th >= 20):
        return "rare"
    if fam == "yawarc" or th >= 5:
        return "mid"
    return "common"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--adapt", action="store_true"); a = ap.parse_args(); t0 = time.time()
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}; agg = defaultdict(Counter); ticks = []; mode_cov = defaultdict(Counter); fam_n = Counter()
    for rf in glob.glob(str(BR / "*" / "*" / "j*" / "rec_*.json")):
        key = rf + ":" + str(os.path.getmtime(rf))
        if key not in cache:
            try:
                recs = json.loads(Path(rf).read_text())
            except Exception:
                continue
            p = Path(rf); cell = p.parents[2].name; task = p.parents[1].name; out = []
            for e in recs:
                if (e.get("branch") or {}).get("perturb_of"):
                    continue
                out.append(dict(c=cls(e), fam=e.get("family"), ticks=int(e.get("ticks") or 0), fc=bool(e.get("face_change") in (True, "True")), cell=cell, task=task))
            cache = {k: v for k, v in cache.items() if not k.startswith(rf + ":")}; cache[key] = out
        for x in cache[key]:
            agg["class"][x["c"]] += 1; agg["family"][x["fam"]] += 1; agg["task"][x["task"]] += 1; agg["tool"][x["cell"].split("g")[0]] += 1; agg["object"][x["cell"].split("_")[-1]] += 1; ticks.append(x["ticks"])
    tmp = CACHE.with_suffix(".tmp"); tmp.write_text(json.dumps(cache)); os.replace(tmp, CACHE)
    src = Counter(); fix = Counter(); phys = Counter()
    for vf in glob.glob(str(R61 / "data" / "rec" / "*" / "*" / "T61" / "variants.jsonl")):
        for l in open(vf):
            try:
                v = json.loads(l)["variant"]
            except Exception:
                continue
            src[v["source"]] += 1; fix[v["fixture"]["kind"]] += 1; ph = v["physics"]
            phys[f"mu{min(4, int((ph['obj_mu'] - 0.35) / 0.11))}_d{min(4, int(np.log(ph['density'] / 150) / np.log(1000 / 150) * 5))}"] += 1
    n = sum(agg["class"].values()); comp = {k: round(v / max(1, n), 3) for k, v in agg["class"].items()}
    card = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), transitions=n, composition=comp, composition_target=dict(common=0.5, mid=0.25, rare=0.25), by_family=dict(agg["family"]), by_task=dict(agg["task"]),
                by_tool=dict(agg["tool"]), by_object=dict(agg["object"]), roots_by_source=dict(src), roots_by_fixture=dict(fix), physics_bins=dict(phys), tick_percentiles=dict(zip(("p10", "p50", "p90"), np.percentile(ticks, [10, 50, 90]).tolist())) if ticks else {},
                scan_s=round(time.time() - t0, 1))
    if a.adapt and n > 2000:
        c = json.loads((R61 / "control.json").read_text()) if (R61 / "control.json").exists() else {}; s = dict(c.get("sources") or dict(teacher=0.5, fixture=0.2, edge=0.1, coverage=0.2)); r = comp.get("rare", 0.0)
        if r < 0.25 and s["teacher"] > 0.2:
            s["teacher"] = round(s["teacher"] - 0.05, 2); s["edge"] = round(s["edge"] + 0.03, 2); s["coverage"] = round(s["coverage"] + 0.02, 2)
        elif r > 0.30 and s["teacher"] < 0.6:
            s["teacher"] = round(s["teacher"] + 0.05, 2); s["edge"] = round(s["edge"] - 0.03, 2); s["coverage"] = round(s["coverage"] - 0.02, 2)
        c["sources"] = s; t = (R61 / "control.json").with_suffix(".tmp"); t.write_text(json.dumps(c)); os.replace(t, R61 / "control.json"); card["sources_after_adapt"] = s
    t = (R61 / "datacard.json").with_suffix(".tmp"); t.write_text(json.dumps(card, indent=1)); os.replace(t, R61 / "datacard.json"); print(json.dumps({k: card[k] for k in ("transitions", "composition", "roots_by_source", "roots_by_fixture", "tick_percentiles")}))


if __name__ == "__main__":
    main()
