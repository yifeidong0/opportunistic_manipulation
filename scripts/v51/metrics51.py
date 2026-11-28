"""Phase 5.1 metrics from the immutable registries (CLAUDE_INSTRUCTIONS_51 §9): coverage (occupied cells at three resolutions, raw and
symmetry-reduced; AUC vs charged ticks; effective cells; distinct support / contact-mode partitions; realised macro transitions; reached-only
vs constructed-only coverage), connectivity (executed-edge graph at three node tolerances: canonical-root-reachable cells, union-reference
fraction, landmark pairwise reachability, WCC / SCC, bridge transitions, path cost), diversity / efficiency (signatures proposed / executed,
duplicates skipped, executed near-duplicate rate by continuous audit, unique cells / edges / macro transitions per 1,000 ticks and per hour,
budget fractions, action entropy, loss / abort / invalid-restore / no-contact rates). Every quantity is truncated at the registered budget.
  PYTHONPATH=src python scripts/v51/metrics51.py --runs results/phase_5_1/runs/dev --budget 4000 --out results/phase_5_1/analysis/dev"""
import argparse, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "src")
from opportunistic_play.phase51 import desc51 as D, density51 as DEN, graph51 as GR
from opportunistic_play.phase51.registry51 import Registry


def load_run(d, budget):
    r = Registry(d, Path(d).name); S = [s for s in r.load("state") if s["tick"] <= budget]; T = [t for t in r.load("transition") if t["tick_at_end"] <= budget]; P = [p for p in r.load("proposal") if p["tick"] <= budget]; Q = [q for q in r.load("reset") if q["tick"] <= budget]; C = [c for c in r.load("charge") if c["tick"] <= budget]
    I = json.loads((Path(d) / "index.json").read_text()) if (Path(d) / "index.json").exists() else {}
    return dict(dir=str(d), arm=I.get("manifest", {}).get("arm", Path(d).name.split("_s")[0]), seed=I.get("manifest", {}).get("args", {}).get("seed"), S=S, T=T, P=P, Q=Q, C=C, wall=I.get("seconds"), charged=min(I.get("ticks", 0), budget))


def entropy(counter):
    v = np.array(list(counter.values()), float); p = v / max(v.sum(), 1); return float(-(p * np.log(p + 1e-12)).sum())


def coverage(run, budget):
    S = run["S"]; T = run["T"]; out = {}; desc_of = {s["state_id"]: s["phi_raw"] for s in S}
    states = [(s["phi_raw"], s["state_id"], s["origin"], s["tick"]) for s in S]
    for res in range(3):
        for red in (False, True):
            t, c = DEN.coverage_curve(states, budget, res=res, reduced=red); key = f"cells_r{res}{'_red' if red else ''}"; out[key] = int(c[-1]) if len(c) else 0; out[key + "_auc"] = DEN.auc(t, c, budget)
            out[key + "_curve"] = [[int(a), int(b)] for a, b in zip(t, c)]
    for name, orig in (("reached", {"reached", "canonical_root"}), ("constructed", {"constructed_reset"})):
        t, c = DEN.coverage_curve(states, budget, res=1, origins=orig); out[f"cells_r1_{name}"] = int(c[-1]) if len(c) else 0
    both = set(D.cell_key(s["phi_raw"], 1) for s in S if s["origin"] in ("reached", "canonical_root")) & set(D.cell_key(s["phi_raw"], 1) for s in S if s["origin"] == "constructed_reset"); out["cells_r1_overlap"] = len(both)
    den = DEN.DensityIndex()
    for s in S:
        den.add(s["phi_raw"], episode=s["state_id"], root=s.get("root", "r"), origin=s["origin"])
    summ = den.summary(); out["effective_cells_r1"] = summ["res1"]["effective_cells"]; out["partitions"] = summ["partitions"]; out["mode_combos"] = len({(s["phi_raw"]["support"], s["phi_raw"]["table"], s["phi_raw"]["fixture"], s["phi_raw"]["tool"], s["phi_raw"]["tool_mode"]) for s in S})
    out["macro_transitions"] = len(DEN.macro_transitions(T, desc_of)); out["face_changes"] = int(sum(bool(t.get("face_change")) for t in T)); k = max(run["charged"], 1) / 1000.0; out["cells_r1_per_1k"] = out["cells_r1"] / k; out["macro_per_1k"] = out["macro_transitions"] / k
    return out


def connectivity(run, budget, landmarks=None):
    S = run["S"]; T = [t for t in run["T"] if t["accepted_for_discovery"] or True]; out = {}
    for res in range(3):
        G, node_of, roots, lost = GR.build(S, T, res=res); m, reach = GR.metrics(G, roots, landmarks.get(res) if landmarks else None); out[f"r{res}"] = m; out[f"r{res}"]["reach_set"] = sorted(reach)
    G, node_of, roots, lost = GR.build(S, T, res=1); t, c = GR.reached_cells_over_ticks(S, T, res=1); out["r1"]["reached_curve"] = [[int(a), int(b)] for a, b in zip(t, c)]; out["r1"]["reached_auc"] = DEN.auc(t, c, budget); out["r1"]["edges_per_1k"] = out["r1"]["edges"] / (max(run["charged"], 1) / 1000.0)
    out["r1"]["lost_terminal_nodes"] = len(lost); return out


def efficiency(run, budget):
    T = run["T"]; P = run["P"]; C = run["C"]; out = {}; st = Counter(p["status"] for p in P); out["proposed"] = len(P); out["skipped_duplicates"] = st.get("skipped_as_duplicate", 0); out["infeasible"] = st.get("infeasible", 0); out["executed"] = len(T)
    # executed near-duplicate audit: exact key repeats or continuous distance < threshold to an earlier executed transition at the same source cell
    seen_keys = Counter(); by_cell = defaultdict(list); dup_exact = 0; dup_near = 0; disc = [t for t in T if t["accepted_for_discovery"]]
    for t in disc:
        key = t["source_action_signature"]; cell = key.split("|")[0:8]; cell = "|".join(cell); u = t["full_action_parameters"]; _, vec = D.action_signature(u, cell, None, "")
        if seen_keys[key] > 0:
            dup_exact += 1
        elif any(np.linalg.norm(vec - v) < D.FREEZE["novelty_threshold"] for v in by_cell[cell + "|" + t["primitive_family"]]):
            dup_near += 1
        seen_keys[key] += 1; by_cell[cell + "|" + t["primitive_family"]].append(vec)
    out["executed_discovery"] = len(disc); out["executed_exact_duplicates"] = dup_exact; out["executed_near_duplicates"] = dup_near; out["executed_near_duplicate_rate"] = (dup_exact + dup_near) / max(len(disc), 1)
    nb = [t for t in disc if not t.get("boundary_probe")]; seen2 = Counter(); by2 = defaultdict(list); d2 = 0
    for t in nb:
        key = t["source_action_signature"]; cell = "|".join(key.split("|")[0:8]); _, vec = D.action_signature(t["full_action_parameters"], cell, None, "")
        if seen2[key] > 0 or any(np.linalg.norm(vec - v) < D.FREEZE["novelty_threshold"] for v in by2[cell + "|" + t["primitive_family"]]):
            d2 += 1
        seen2[key] += 1; by2[cell + "|" + t["primitive_family"]].append(vec)
    out["boundary_probes"] = len(disc) - len(nb); out["executed_near_duplicate_rate_excl_boundary"] = d2 / max(len(nb), 1)
    out["unique_signatures"] = len(seen_keys); kinds = Counter();
    for c in C:
        kinds[c["kind"]] += int(c["ticks"])
    tot = max(sum(kinds.values()), 1); out["budget_fractions"] = {k: v / tot for k, v in kinds.items()}; out["entry_fail_proposals"] = st.get("infeasible", 0)
    out["action_entropy"] = dict(family=entropy(Counter(t["primitive_family"] for t in disc)), signature=entropy(Counter(t["source_action_signature"] for t in disc)), patch=entropy(Counter(t["source_action_signature"].split("|")[9] if len(t["source_action_signature"].split("|")) > 9 else "" for t in disc)))
    n = max(len(T), 1); out["loss_rate"] = sum(bool(t["object_lost"]) for t in T) / n; out["safety_abort_rate"] = sum(bool(t["safety_abort"]) for t in T) / n; out["no_contact_rate"] = sum(1 for t in T if t["termination_reason"].startswith("no_contact")) / n
    Q = run["Q"]; out["invalid_restore_rate"] = sum(1 for q in Q if not q["restore_ok"]) / max(len(Q), 1); out["verification_ticks"] = kinds.get("verification", 0); out["unique_signatures_per_1k"] = len(seen_keys) / (max(run["charged"], 1) / 1000.0)
    if run.get("wall"):
        out["unique_signatures_per_hour"] = len(seen_keys) / (run["wall"] / 3600.0)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", required=True); ap.add_argument("--budget", type=int, required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    dirs = sorted(p for p in Path(a.runs).iterdir() if (p / "registry").exists()); runs = [load_run(d, a.budget) for d in dirs]; out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    # union reference set and frozen landmarks (cells occupied by >= half of the matched runs at the node tolerance)
    occ = {res: Counter() for res in range(3)}
    for r in runs:
        for res in range(3):
            for n in {GR.node_id(s["phi_raw"], res) for s in r["S"]}:
                occ[res][n] += 1
    landmarks = {res: sorted(n for n, c in occ[res].items() if c >= max(2, math.ceil(len(runs) / 2))) for res in range(3)}; union = {res: len(occ[res]) for res in range(3)}
    rows = []
    for r in runs:
        cov = coverage(r, a.budget); con = connectivity(r, a.budget, landmarks); eff = efficiency(r, a.budget)
        for res in range(3):
            con[f"r{res}"]["union_reference_fraction"] = con[f"r{res}"]["reached_from_root"] / max(union[res], 1)
        rows.append(dict(arm=r["arm"], seed=r["seed"], dir=r["dir"], charged=r["charged"], wall_s=r["wall"], coverage=cov, connectivity=con, efficiency=eff))
    (out / "metrics.json").write_text(json.dumps(dict(budget=a.budget, union_cells=union, landmarks={k: len(v) for k, v in landmarks.items()}, runs=rows), indent=1, default=lambda o: (o.tolist() if hasattr(o, "tolist") else str(o))))
    L = [f"| arm | seed | charged | cells 5 mm / 10 mm / 20 mm (reduced) | AUC 10 mm | reached cells 10 mm (frac of union {union[1]}) | reached AUC | WCC / SCC max | bridges | macro transitions | landmark pairs reachable | exec. near-dup rate | skipped dup | unique sig / 1k | loss | wall s |", "|---|---:|---:|---|---:|---|---:|---|---:|---:|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        c = r["coverage"]; k = r["connectivity"]["r1"]; e = r["efficiency"]
        L.append(f"| {r['arm']} | {r['seed']} | {r['charged']} | {c['cells_r0']} / {c['cells_r1']} / {c['cells_r2']} ({c['cells_r1_red']}) | {c['cells_r1_auc']:.1f} | {k['reached_from_root']} ({k['union_reference_fraction']:.2f}) | {k['reached_auc']:.1f} | {k['wcc_max']} / {k['scc_max']} | {k['bridge_transitions']} | {c['macro_transitions']} | {k.get('landmark_reachable_pairs', '–')} / {k.get('landmark_pairs', '–')} | {e['executed_near_duplicate_rate']:.2f} | {e['skipped_duplicates']} | {e['unique_signatures_per_1k']:.1f} | {e['loss_rate']:.2f} | {r['wall_s']:.0f} |" if r["wall_s"] else "")
    L.append(f"\nTolerance sensitivity (reached cells from canonical roots): " + "; ".join(f"{r['arm']} s{r['seed']}: 5 mm/5° {r['connectivity']['r0']['reached_from_root']}, 10 mm/15° {r['connectivity']['r1']['reached_from_root']}, 20 mm/30° {r['connectivity']['r2']['reached_from_root']}" for r in rows))
    L.append("\nReached-only vs constructed-only coverage (10 mm cells): " + "; ".join(f"{r['arm']} s{r['seed']}: reached {r['coverage']['cells_r1_reached']}, constructed {r['coverage']['cells_r1_constructed']}, overlap {r['coverage']['cells_r1_overlap']}" for r in rows))
    L.append("\nBudget fractions: " + "; ".join(f"{r['arm']} s{r['seed']}: " + ", ".join(f"{k} {v:.2f}" for k, v in sorted(r['efficiency']['budget_fractions'].items())) for r in rows))
    (out / "table.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
