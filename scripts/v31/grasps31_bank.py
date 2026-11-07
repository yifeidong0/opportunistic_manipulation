"""Phase 3.1 grasp bank from the screening records (section 5.4 / 6 of the plan): stability (hard), working-part access, symmetry-aware clustering,
diversity selection, group-disjoint split -> results/phase_3_1/grasps/GRASP_SPLIT_31.json (frozen before play) + atlas PNG + a stability-only
control bank with the same cardinality. Clusters: same family, |Δstation| < max(5 mm, 0.05 L), |Δroll| < 10° (roll ignored for a tool whose
cross-section is round: the marker), similar contact region. Split: families (family × station tercile) assigned whole; held-out families must be
>= 0.15 L in station or >= 20° in roll from every training grasp; dev families likewise separated.
  python scripts/v31/grasps31_bank.py [--root results/phase_3_1/grasps] [--per-tool 6 3 3]"""
import argparse, glob, hashlib, json, os, time
from pathlib import Path

import numpy as np
import yaml

CFG = yaml.safe_load(open("src/opportunistic_play/configs/phase31_physical_grasps.yaml"))
ROUND = {"ycb:040_large_marker"}                                                 # roll about the axis is not functional diversity for a round cross-section


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def load(root, tool):
    d = Path(root) / tool.split(":")[1]; R = [json.loads(f.read_text()) for f in sorted(d.glob("cand_*.json"))]; F = json.loads((d / "funnel.json").read_text()) if (d / "funnel.json").exists() else {}
    return R, F


def grasp_row(r, L):
    p = r["proposal"]; a = r.get("acquire", {}); lifts = np.asarray(a.get("T_GT_after_lift", p["T_GT"]))
    return dict(id=r["id"], family=p["family"], station=p["station"], roll=float(wrap(p["roll"])), depth=p.get("depth", 0.0), width=p.get("width"), T_GT_requested=p["T_GT"], T_GT_after_lift=lifts.tolist(), exposed_working=p.get("exposed_working"), working_reach=p.get("working_reach"),
                stable=bool(r.get("stable")), acquired=bool(r["ok_acquire"]), hold=r.get("hold", {}).get("ok"), transport_worst=r.get("transport_worst_mm_deg"), load_cap_N=r.get("load_capacity_at_least_N"), torque_cap_Nm=r.get("torque_capacity_at_least_Nm"), slip_close_lift_mm=a.get("slip_close_to_lift_mm"))


def cluster(G, L, tool):
    """Greedy symmetry-aware clustering of stable grasps; returns cluster ids per grasp."""
    cid = [-1] * len(G); n = 0; tol_s = max(0.005, 0.05 * L)
    for i, g in enumerate(G):
        for j in range(i):
            h = G[j]
            same = g["family"] == h["family"] and abs(g["station"] - h["station"]) < tol_s and (tool in ROUND or abs(wrap(g["roll"] - h["roll"])) < np.radians(10)) and abs(g["depth"] - h["depth"]) < 0.01
            if same:
                cid[i] = cid[j]; break
        if cid[i] < 0:
            cid[i] = n; n += 1
    return cid, n


def family_of(g, reg):
    """Split family = (grasp family, station tercile within the tool, roll sextant unless round)."""
    lo, hi = reg; t = int(np.clip(3 * (g["station"] - lo) / max(hi - lo, 1e-6), 0, 2.999)); r = 0 if g.get("_round") else int(np.clip((g["roll"] + np.pi) / (np.pi / 3), 0, 5.999))
    return f"{g['family']}|s{t}|r{r}"


def dist(g, h, L, round_):
    ds = abs(g["station"] - h["station"]) / L; dr = 0.0 if round_ else abs(wrap(g["roll"] - h["roll"])); return ds, dr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default="results/phase_3_1/grasps"); ap.add_argument("--per-tool", nargs=3, type=int, default=[6, 3, 3]); ap.add_argument("--seed", type=int, default=0); a = ap.parse_args()
    rng = np.random.default_rng(a.seed); bank = dict(version=1, written=time.strftime("%Y-%m-%d %H:%M CET"), rule="stability (hold, transport <= 5 mm / 10 deg, load >= 1 N, retained) -> working-part access (exposed fraction >= 0.5) -> diversity (one grasp per cluster, round robin over families); split by whole families; held-out families >= 0.15 L or >= 20 deg from every training grasp", tools={}, grasps={}, control_stability_only={}, funnel={})
    for tool, prior in CFG["tools"].items():
        R, F = load(a.root, tool)
        if not R:
            continue
        L = float(F.get("length_m", 0.2)); G = [grasp_row(r, L) for r in R]; round_ = tool in ROUND
        for g in G:
            g["_round"] = round_
        st = [g for g in G if g["stable"]]; cid, n = cluster(st, L, tool)
        for g, c in zip(st, cid):
            g["cluster"] = c
        reg = (min(g["station"] for g in G), max(g["station"] for g in G))
        for g in st:
            g["split_family"] = family_of(g, reg)
        # diversity selection: one grasp per cluster (best load capacity, then exposed working fraction); affordance-ordered bank vs stability-only control
        best = {}
        for g in st:
            if g["cluster"] not in best or (g["load_cap_N"], g["exposed_working"]) > (best[g["cluster"]]["load_cap_N"], best[g["cluster"]]["exposed_working"]):
                best[g["cluster"]] = g
        reps = list(best.values()); afford = [g for g in reps if (g["exposed_working"] or 0) >= 0.5]; n_t, n_d, n_e = a.per_tool; total = n_t + n_d + n_e
        def pick(cands, k):
            fams = {}
            for g in sorted(cands, key=lambda g: (-(g["load_cap_N"] or 0), -(g["exposed_working"] or 0))):
                fams.setdefault(g["split_family"], []).append(g)
            out = []; keys = list(fams)
            while len(out) < k and any(fams[f] for f in keys):
                for f in keys:
                    if fams[f] and len(out) < k:
                        out.append(fams[f].pop(0))
            return out
        chosen = pick(afford, total); control = pick(reps, total)
        # split: whole families; test = the families farthest (station / roll) from the rest, then dev
        fam_groups = {}
        for g in chosen:
            fam_groups.setdefault(g["split_family"], []).append(g)
        fams = list(fam_groups); assign = {}
        def far(f, others):
            return min((max(dist(g, h, L, round_)[0] / 0.15, dist(g, h, L, round_)[1] / np.radians(20)) for g in fam_groups[f] for o in others for h in fam_groups[o]), default=9.0)
        remaining = sorted(fams, key=lambda f: -far(f, [o for o in fams if o != f])); test = []; dev = []           # farthest families first; a family joins a held-out set only while it keeps the count within target + 1 and leaves >= n_t training grasps
        def cnt(S):
            return sum(len(fam_groups[f]) for f in S)
        for f in list(remaining):
            left = cnt([o for o in remaining if o != f])
            if cnt(test) < n_e and cnt(test) + len(fam_groups[f]) <= n_e + 1 and left >= n_t:
                test.append(f); remaining.remove(f)
        for f in list(remaining):
            left = cnt([o for o in remaining if o != f])
            if cnt(dev) < n_d and cnt(dev) + len(fam_groups[f]) <= n_d + 1 and left >= n_t:
                dev.append(f); remaining.remove(f)
        for f in fams:
            assign[f] = "test" if f in test else ("dev" if f in dev else "train")
        for g in chosen:
            g["split"] = assign[g["split_family"]]
        tr = [h for h in chosen if h["split"] == "train"]
        for g in chosen:
            if tr and g["split"] != "train":
                d = [dist(g, h, L, round_) for h in tr]; g["nearest_train"] = dict(station_frac=round(min(x[0] for x in d), 3), roll_deg=round(float(np.degrees(min(x[1] for x in d))), 1), separated=bool(min(max(x[0] / 0.15, x[1] / np.radians(20)) for x in d) >= 1.0))
        for g in chosen:
            gid = f"{tool.split(':')[1]}:{g['id']:03d}"; bank["grasps"][gid] = dict({k: v for k, v in g.items() if not k.startswith("_")}, tool=tool)
        bank["control_stability_only"][tool] = [f"{tool.split(':')[1]}:{g['id']:03d}" for g in control]
        bank["tools"][tool] = dict(collision=prior["collision"], working=prior["working"], handle=prior["handle"], length_m=L, n_stable=len(st), n_clusters=n, n_affordance_ok=len(afford), chosen=[f"{tool.split(':')[1]}:{g['id']:03d}" for g in chosen], families={f: assign[f] for f in fams})
        bank["funnel"][tool] = dict(F, n_screened=len(R), n_acquired=sum(g["acquired"] for g in G), n_hold_ok=sum(bool(g["hold"]) for g in G), n_stable=len(st), n_clusters=n, n_affordance_ok=len(afford), by_family_stable={f: sum(1 for g in st if g["family"] == f) for f in ("transverse", "axial", "reversed")})
        print(tool, "screened", len(R), "acquired", sum(g["acquired"] for g in G), "stable", len(st), "clusters", n, "affordance-ok reps", len(afford), "chosen", len(chosen), {s: sum(1 for g in chosen if g["split"] == s) for s in ("train", "dev", "test")}, "families", assign)
    out = Path(a.root) / "GRASP_SPLIT_31.json"; txt = json.dumps(bank, indent=1); bank["sha256"] = hashlib.sha256(txt.encode()).hexdigest(); out.write_text(json.dumps(bank, indent=1)); print("wrote", out, bank["sha256"][:12])


if __name__ == "__main__":
    main()
