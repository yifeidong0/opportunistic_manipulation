"""Phase 3.2 grasp bank and split (frozen before play). Per tool: stable screened grasps -> clusters (same family, |d station_frac| < 0.05,
|d roll| < 10 deg unless the cross-section is round, |d depth| < 1 cm) -> representative = least transport slip -> bank (<= 14 per tool, round robin
over families, spread over stations) -> inclusion rule (>= 3 clusters in >= 2 families) -> held-out family per tool (deterministic choice among
families with >= 2 clusters such that the seen families keep a conventional AND a non-conventional family when possible; fallback when no family
qualifies: station-tercile groups separated by >= 0.15 L or >= 20 deg from every seen grasp of the family). Matrix grasps: 3 seen from different
families (affordance coverage first) and up to 3 held-out (spread over stations).
  python scripts/v32/grasps32_bank.py -> docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json (+ results copy)"""
import glob, hashlib, json, time
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

CFG = yaml.safe_load(open("src/opportunistic_play/configs/phase32_tools.yaml")); ROOT = Path("results/phase_3_2/grasps"); ROUND = {"ycb:040_large_marker"}
CONV = {"T-handle", "A-handle"}; UNCONV = {"T-head", "A-head"}; MAXB = 14


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def rows(tool):
    d = ROOT / tool.split(":")[1]; out = []
    for f in sorted(d.glob("cand_*.json")):
        r = json.loads(f.read_text()); p = r["proposal"]; a = r.get("acquire", {})
        out.append(dict(cand=r["id"], family=p["family"], affordance=p["affordance"], station=p["station"], station_frac=p["station_frac"], roll=float(wrap(p["roll"])), depth=p.get("depth", 0.0), width=p.get("width"), exposed=p.get("exposed"),
                        T_GT_requested=p["T_GT"], T_GT_after_lift=a.get("T_GT_after_lift"), stable=bool(r.get("stable")), acquired=bool(r.get("ok_acquire")), transport_worst=r.get("transport_worst_mm_deg"), load_cap_N=r.get("load_capacity_at_least_N"),
                        torque_cap_Nm=r.get("torque_capacity_at_least_Nm"), release_fell=(r.get("release") or {}).get("fell")))
    return out


def cluster(G, tool):
    reps = []
    for g in sorted(G, key=lambda g: (g["transport_worst"] or [9e9])[0] + 0.5 * (g["transport_worst"] or [0, 9e9])[1]):
        same = [h for h in reps if h["family"] == g["family"] and abs(h["station_frac"] - g["station_frac"]) < 0.05 and (tool in ROUND or abs(wrap(h["roll"] - g["roll"])) < np.radians(10)) and abs(h["depth"] - g["depth"]) < 0.01]
        if same:
            same[0]["cluster_size"] += 1
        else:
            reps.append(dict(g, cluster_size=1))
    return reps


def spread(C, k):
    """k clusters of one family spread over stations (sorted by station, evenly indexed)."""
    C = sorted(C, key=lambda g: g["station_frac"])
    if len(C) <= k:
        return C
    idx = np.unique(np.round(np.linspace(0, len(C) - 1, k)).astype(int)); return [C[i] for i in idx]


def main():
    tools = {}; grasps = {}; summary = {}
    for tool, prior in CFG["tools"].items():
        R = rows(tool); F = json.loads((ROOT / tool.split(":")[1] / "funnel.json").read_text()) if (ROOT / tool.split(":")[1] / "funnel.json").exists() else {}
        S = [g for g in R if g["stable"]]; C = cluster(S, tool); byf = {}
        for c in C:
            byf.setdefault(c["family"], []).append(c)
        fams = sorted(byf); included = len(C) >= 3 and len(fams) >= 2
        tools[tool] = dict(category=prior["category"], collision=prior["collision"], working_end=prior["working_end"], working=prior["working"], handle=prior["handle"], conventional=prior["conventional"], note=prior.get("note"),
                           funnel=dict(n_proposed=F.get("n_proposed"), n_geometry_feasible=F.get("n_geometry_feasible"), n_screened=len(R), n_acquired=sum(g["acquired"] for g in R), n_stable=len(S), n_clusters=len(C), stable_by_family=dict(Counter(g["family"] for g in S)), clusters_by_family={f: len(v) for f, v in byf.items()}),
                           mass_kg=F.get("tool_mass_kg"), length_m=F.get("length_m"), included=bool(included), reason=None if included else f"{len(C)} clusters in {len(fams)} families (rule: >= 3 in >= 2)")
        if not included:
            summary[tool] = tools[tool]["reason"]; continue
        # bank: round robin over families, each family's clusters spread over stations
        per = {f: spread(v, MAXB) for f, v in byf.items()}; bank = []; i = 0
        while len(bank) < MAXB and any(per.values()):
            for f in fams:
                if per[f] and len(bank) < MAXB:
                    bank.append(per[f].pop(len(per[f]) // 2 if i % 2 else 0))
            i += 1
        bf = {}
        for g in bank:
            bf.setdefault(g["family"], []).append(g)
        h = int(hashlib.sha256((tool + ":32").encode()).hexdigest(), 16)
        def ok_choice(f):
            seen = set(bf) - {f}; return bool(seen & CONV) and bool(seen & (UNCONV | {"T-mid"}))
        cand = [f for f in sorted(bf) if len(bf[f]) >= 2 and len(bf) >= 3]; pref = [f for f in cand if ok_choice(f)] or cand
        if not pref and len(bf) == 2:                                                 # two families: hold out one whole family if the other keeps >= 3 clusters (rule added 09:40, before play)
            pref = [f for f in sorted(bf) if len(bf[f]) >= 2 and sum(len(v) for k_, v in bf.items() if k_ != f) >= 3]
        if pref:
            held = pref[h % len(pref)]; mode = "family"
            for g in bank:
                g["split"] = "test" if g["family"] == held else "train"
        else:                                                                         # fallback: separated station-tercile groups
            held = None; mode = "tercile"
            for g in bank:
                g["split"] = "train"
            groups = {}
            for g in bank:
                groups.setdefault((g["family"], min(2, int(3 * g["station_frac"]))), []).append(g)
            for key in sorted(groups, key=lambda k: (-len(groups[k]), (h >> 3) % 7, k)):
                fam_left = [g for g in bank if g["family"] == key[0] and g["split"] == "train" and g not in groups[key]]
                if not fam_left:
                    continue
                if all(min(abs(g["station_frac"] - s["station_frac"]) for s in fam_left) >= 0.15 or min(abs(np.degrees(wrap(g["roll"] - s["roll"]))) for s in fam_left) >= 20 for g in groups[key]):
                    for g in groups[key]:
                        g["split"] = "test"
                if sum(g["split"] == "test" for g in bank) >= 3:
                    break
        seen = [g for g in bank if g["split"] == "train"]; test = [g for g in bank if g["split"] == "test"]
        # matrix grasps: 3 seen from different families, affordance coverage first (conventional, unconventional, mid), then stability
        order = sorted(seen, key=lambda g: ((g["transport_worst"] or [9e9])[0], g["cand"])); ms = []; used = set()
        for want in (CONV, UNCONV, {"T-mid"}, CONV | UNCONV | {"T-mid"}):
            for g in order:
                if g["family"] in want and g["family"] not in used and len(ms) < 3:
                    ms.append(g); used.add(g["family"]); break
        for g in order:
            if len(ms) < 3 and g not in ms:
                ms.append(g)
        mt = spread(test, 3)
        for g in bank:
            g["matrix"] = bool(g in ms or g in mt)
        tools[tool].update(held_out_family=held, split_mode=mode, n_bank=len(bank), n_train=len(seen), n_test=len(test), matrix_seen=[f"{tool[4:]}:{g['cand']:03d}" for g in ms], matrix_held_out=[f"{tool[4:]}:{g['cand']:03d}" for g in mt])
        for g in bank:
            gid = f"{tool[4:]}:{g['cand']:03d}"; grasps[gid] = dict(g, tool=tool, id=gid)
        summary[tool] = dict(bank=len(bank), train=len(seen), test=len(test), held=held, mode=mode, families=sorted(bf), matrix=len(ms) + len(mt))
    inc = [t for t in tools if tools[t]["included"]]
    body = dict(kind="phase32_grasp_bank", version="3.2", frozen=time.strftime("%Y-%m-%d %H:%M CET"), config="src/opportunistic_play/configs/phase32_tools.yaml", inclusion_rule=CFG["inclusion_rule"], n_tools_included=len(inc), tools=tools, grasps=grasps,
                rule="clusters: same family, |d station_frac| < 0.05, |d roll| < 10 deg (round tools: roll ignored), |d depth| < 1 cm; bank <= 14 per tool round robin over families; held-out = one whole family per tool (or separated station terciles)")
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, default=float).encode()).hexdigest()
    for out in (Path("docs/cross_effector_wm_3_2/GRASP_SPLIT_32.json"), Path("results/phase_3_2/grasps/GRASP_SPLIT_32.json")):
        tmp = out.with_suffix(".tmp"); tmp.write_text(json.dumps(body, indent=1, default=float)); tmp.replace(out)
    print(len(inc), "tools included of", len(tools), "; sha", body["sha256"][:12])
    for t, s in summary.items():
        print(" ", t[4:].ljust(26), s)


if __name__ == "__main__":
    main()
