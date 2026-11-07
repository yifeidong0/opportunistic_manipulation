"""Phase 2.14 play analysis -> summary JSON. Units: a session = (arm, seed, context); every session is truncated at the context's charged-tick
budget (edges whose charged_after <= budget), so all arms are compared at identical simulated cost, counterfactual branches included. Per session:
distinct nodes / transitions and their discovery curves (grid of DESIGN metrics.grid: 5 / 10 / 20 / 50 / 100 % of the budget), node-curve AUC,
tool-induced settled face changes, fixture-assisted ones, flat-to-standing/edge transitions (settled destination tipping ease >= 1 from a source
below 1), standing/edge-to-face-change conversion, first rare event (censored), archive diagnostics (restores, selection entropy, repeated
expansions, dead ends, new-node yield per expansion), the transfer funnel (Gt / Gts), high-force ticks and RSS. Paired contrasts over (context, seed)
with a cluster bootstrap (4,000 resamples). Restore sensitivity: curves recomputed with every archive restore charged 50 / 200 equivalent ticks.
  python scripts/v214/analyze214.py --root results/phase_2_14/play --arms U G0c Ua Gg --seeds 1 2 3 --out results/phase_2_14/summary_play.json"""
import argparse, json, os
from collections import Counter
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("--root", default="results/phase_2_14/play"); ap.add_argument("--arms", nargs="+", default=["U", "G0c", "Ua", "Gg"]); ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3]); ap.add_argument("--ctxs", default="primary")
ap.add_argument("--out", default="results/phase_2_14/summary_play.json"); ap.add_argument("--pairs", nargs="+", default=["Gg-G0c", "Gg-Ua", "G0c-U", "Ua-U", "Gg-U", "Gn-Gg", "Gn-Ua", "Gn-G0c", "Gn-U", "Gh-G0c", "Gh-Gg", "Gh-Gn", "Gh-U", "Gh-Ua", "Gv-G0c", "Gv-Gvs", "Gvs-G0c", "Gv-U", "Gt-G0c", "Gt-Gts", "Gts-G0c", "G0-U", "G0-G0c"]); ap.add_argument("--restore-cost", nargs="+", type=int, default=[0, 50, 200]); a = ap.parse_args()
D = json.load(open(os.environ.get("P214_DESIGN", "results/phase_2_14/DESIGN_214.json"))); ROOT = Path(a.root)
# Phase 2.15 designs carry no metrics block: the 2.14 grid applies
GRID = D.get("metrics", {}).get("grid") or json.load(open("results/phase_2_14/DESIGN_214.json"))["metrics"]["grid"]; CTXS = D["primary"] if a.ctxs == "primary" else (D["ood"] if a.ctxs == "ood" else a.ctxs.split(","))


def boot(vals, n=4000, seed=0):
    v = np.asarray([x for x in vals if x is not None], float)
    if len(v) < 2:
        return None
    rng = np.random.default_rng(seed); b = [rng.choice(v, len(v)).mean() for _ in range(n)]; return [round(float(v.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), len(v)]


def curves(E, B, cost_per_restore=0, restores_before=None):
    nodes, trans = set(), set(); cn, ct = [], []; first = {}
    for e in E:
        t = e["charged_after"] + cost_per_restore * (restores_before(e) if restores_before else 0)
        if t > B:
            break
        L = e["labels"]; nodes.add(e["dst"]["key"]); nodes.add(e["src"]["key"]); trans.add((e["src"]["cell"], e["mode"], e["dst"]["cell"])); cn.append((t, len(nodes))); ct.append((t, len(trans)))
        tool_tip = L["face_change"] and L["contact"]; f2s = e["src"]["tip_ease"] < 1.0 <= e["dst"]["tip_ease"] and e["dst"].get("settled", True) and L["contact"]
        for name, cond in (("tool_tip", tool_tip), ("fixture_tip", tool_tip and L["env"]), ("flat_to_standing", f2s), ("new_node", e["dst"]["key"] not in {x["dst"]["key"] for x in E[:E.index(e)]} | {x["src"]["key"] for x in E[:E.index(e)]})):
            if cond and name not in first:
                first[name] = t
    grid = [g * B for g in GRID]; at = lambda c: [next((v for tt, v in reversed(c) if tt <= g), 0) for g in grid]
    return dict(nodes=len(nodes), transitions=len(trans), curve_nodes=at(cn), curve_trans=at(ct), auc_nodes=round(float(np.mean(at(cn))), 3), auc_trans=round(float(np.mean(at(ct))), 3), first=first)


def session(arm, seed, ctx):
    d = ROOT / arm / f"s{seed}" / ctx; f = d / "index.json"; B = D["contexts"][ctx]["budget"]
    if not f.exists():
        return None
    I = json.loads(f.read_text()); G = json.loads((d / "graph.json").read_text()) if (d / "graph.json").exists() else dict(edges=[], visits={}); status = "COMPLETE" if I.get("status") == "COMPLETE" else "PARTIAL"
    E = sorted([e for e in G["edges"] if e["charged_after"] <= B], key=lambda e: e["charged_after"]); dl = []
    for i in range(len(I["scenes"])):
        p = d / f"dlog_{i:05d}.json"
        if p.exists():
            dl += json.loads(p.read_text())
    restores_at = sorted(int(x.get("charged", 0)) for x in [])
    rest_events = []                                                             # charged tick at which each archive restore happened (from the decision log + edges of that decision)
    by_dec = {}
    for e in E:
        by_dec.setdefault((e["scene"], e["decision"]), e["charged_before"])
    for x in dl:
        if x.get("pick", {}).get("restore"):
            nxt = by_dec.get((x["scene"], x["decision"] + 1))
            rest_events.append(nxt if nxt is not None else B)
    rest_events.sort(); rb = lambda e: sum(1 for t in rest_events if t <= e["charged_before"])
    C = {str(c): curves(E, B, c, rb if c else None) for c in a.restore_cost}; main = C["0"]
    stand_src = [e for e in E if e["src"]["tip_ease"] >= 1.0 and e["labels"]["contact"]]; conv = sum(e["labels"]["face_change"] for e in stand_src) / len(stand_src) if stand_src else None
    modes = Counter(e["mode"] for e in E); dec = []
    for sc in I["scenes"]:
        for p in sc.get("path", []):
            dec.append(dict(key=p["node"]["key"], ease=p["node"]["tip_ease"], gap=p["node"]["gap_bin"]))
    picks = [x["pick"] for x in dl if "pick" in x]; ent = [p["entropy"] for p in picks if "entropy" in p]; A = I.get("archive", {}) or {}
    tr = []
    for i in range(len(I["scenes"])):
        tf = d / f"trace_{i:05d}.json"
        if tf.exists():
            tr += json.loads(tf.read_text())
    mp = [m for t in tr for m in t.get("mapped", [])]; gm = [e for e in E if e["family"] == "gmap"]
    funnel = dict(retrieved=len(mp), instantiated=sum(bool(m["inst"]) for m in mp), ik=sum(bool(m.get("ik")) for m in mp), selected=sum(bool(m.get("selected")) for m in mp), executed=sum(bool(m["executed"]) for m in mp), same_mode=sum(bool(m.get("same_mode")) for m in mp), displaced=sum(bool(m.get("displaced")) for m in mp),
                  new_node=sum(e["dst"]["key"] != e["src"]["key"] for e in gm), flat_to_standing=sum(e["src"]["tip_ease"] < 1.0 <= e["dst"]["tip_ease"] for e in gm), face_change=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in gm), window_decisions=sum(bool(t.get("window")) for t in tr))
    sc_cut = sum(1 for sc in I["scenes"] if sc["stat"]["decisions"] < I["manifest"].get("decisions", 12) and sc["wall"] >= 0.97 * I["manifest"].get("scene_limit", 600))
    return dict(arm=arm, seed=seed, ctx=ctx, status=status, ticks=int(min(I["ticks"], B)), budget=B, edges=len(E), scenes=len(I["scenes"]), scenes_wall_cut=sc_cut, decisions=len(dec), restores=int(I.get("restores", 0)), restores_in_budget=len([t for t in rest_events if t <= B]),
                nodes=main["nodes"], transitions=main["transitions"], auc_nodes=main["auc_nodes"], auc_trans=main["auc_trans"], curve_nodes=main["curve_nodes"], curve_trans=main["curve_trans"], curves_cost={c: dict(nodes=v["nodes"], auc_nodes=v["auc_nodes"], curve_nodes=v["curve_nodes"], tool_tips=None) for c, v in C.items()},
                tool_tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] for e in E), fixture_tips=sum(e["labels"]["face_change"] and e["labels"]["contact"] and e["labels"]["env"] for e in E), onsets=sum(e["labels"]["tip_onset"] for e in E), passive_tips=sum(e["labels"]["face_change"] and not e["labels"]["contact"] for e in E),
                flat_to_standing=sum(e["src"]["tip_ease"] < 1.0 <= e["dst"]["tip_ease"] and e["dst"].get("settled", True) and e["labels"]["contact"] for e in E), standing_decisions=sum(x["ease"] >= 1.0 for x in dec), conversion=(round(conv, 3) if conv is not None else None), n_standing_branches=len(stand_src),
                first=main["first"], modes=dict(modes), hi_force_per_1k=round(1000 * sum(e["hi_force_ticks"] for e in E) / max(B, 1), 1), rss_peak_mb=I.get("rss_peak_mb"), seconds=round(I.get("seconds", 0)),
                archive=dict(entries=A.get("entries"), nodes=A.get("nodes"), restores=A.get("restores"), expansions=A.get("expansions"), repeated=A.get("repeated_expansions"), dead_ends=A.get("dead_ends"), new_nodes=A.get("new_nodes"), dropped=A.get("dropped"), mean_entropy=(round(float(np.mean(ent)), 3) if ent else None),
                             yield_per_expansion=(round(A["new_nodes"] / A["expansions"], 3) if A.get("expansions") else None), archive_picks=sum(sc["stat"].get("archive_picks", 0) for sc in I["scenes"]), local_picks=sum(sc["stat"].get("local_picks", 0) for sc in I["scenes"]), no_pool=sum(sc["stat"].get("no_pool", 0) for sc in I["scenes"])),
                funnel=funnel, gmap_edges=len(gm), library=I["manifest"].get("library", []),
                wedge_edges=sum(str(e["family"]).startswith("wedge") for e in E), wedge_tips=sum(bool(e["labels"]["face_change"] and e["labels"]["contact"] and str(e["family"]).startswith("wedge")) for e in E), wedge_onsets=sum(bool(e["labels"]["tip_onset"] and str(e["family"]).startswith("wedge")) for e in E),
                wedge_f2s=sum(bool(e["src"]["tip_ease"] < 1.0 <= e["dst"]["tip_ease"] and e["dst"].get("settled", True) and e["labels"]["contact"] and str(e["family"]).startswith("wedge")) for e in E), wedge_env=sum(bool(e["labels"]["env"] and str(e["family"]).startswith("wedge")) for e in E))


def main():
    S = {}
    for arm in a.arms:
        for s in a.seeds:
            for c in CTXS:
                r = session(arm, s, c)
                if r is not None:
                    S[(arm, s, c)] = r
    for k, v in S.items():                                                    # ticks to 80 % of U's final node count on the same (seed, context)
        ref = S.get(("U",) + k[1:]); v["ticks_to_ref"] = None
        if ref is not None and ref["status"] == "COMPLETE" and v["status"] == "COMPLETE":
            target = 0.8 * ref["nodes"]; grid = [g * v["budget"] for g in GRID]; hit = [g for g, c in zip(grid, v["curve_nodes"]) if c >= target]; v["ticks_to_ref"] = int(hit[0]) if hit else int(v["budget"])
    keys = ["nodes", "transitions", "auc_nodes", "auc_trans", "tool_tips", "fixture_tips", "onsets", "flat_to_standing", "standing_decisions", "ticks_to_ref", "hi_force_per_1k", "wedge_edges", "wedge_tips", "wedge_f2s", "wedge_onsets"]
    arms = {}
    for arm in a.arms:
        V = [v for k, v in S.items() if k[0] == arm and v["status"] == "COMPLETE"]
        if not V:
            continue
        modes = Counter()
        for v in V:
            modes.update(v["modes"])
        arms[arm] = dict(sessions=len(V), partial=sum(1 for k, v in S.items() if k[0] == arm and v["status"] != "COMPLETE"), ticks=sum(v["ticks"] for v in V), edges=sum(v["edges"] for v in V), **{k: sum(v[k] for v in V) for k in ("nodes", "transitions", "tool_tips", "fixture_tips", "onsets", "passive_tips", "flat_to_standing", "decisions", "standing_decisions", "restores", "restores_in_budget", "scenes", "scenes_wall_cut", "wedge_edges", "wedge_tips", "wedge_f2s", "wedge_onsets", "wedge_env")},
                         mean_nodes=round(float(np.mean([v["nodes"] for v in V])), 2), mean_trans=round(float(np.mean([v["transitions"] for v in V])), 2), auc_nodes=round(float(np.mean([v["auc_nodes"] for v in V])), 3), auc_trans=round(float(np.mean([v["auc_trans"] for v in V])), 3),
                         sessions_with_tool_tip=sum(v["tool_tips"] > 0 for v in V), sessions_with_f2s=sum(v["flat_to_standing"] > 0 for v in V), conversion=round(float(np.mean([v["conversion"] for v in V if v["conversion"] is not None])), 3) if any(v["conversion"] is not None for v in V) else None,
                         mode_share={m: round(c / max(sum(modes.values()), 1), 3) for m, c in modes.items()}, hi_force_per_1k=round(float(np.mean([v["hi_force_per_1k"] for v in V])), 1), rss_peak_mb=max((v["rss_peak_mb"] or 0) for v in V), mean_seconds=round(float(np.mean([v["seconds"] for v in V]))),
                         curve_nodes=np.mean([v["curve_nodes"] for v in V], 0).round(2).tolist(), curve_trans=np.mean([v["curve_trans"] for v in V], 0).round(2).tolist(), first={n: [v["first"].get(n) for v in V] for n in ("tool_tip", "fixture_tip", "flat_to_standing", "new_node")},
                         archive={k: (sum((v["archive"][k] or 0) for v in V) if k != "mean_entropy" else (round(float(np.mean([v["archive"][k] for v in V if v["archive"][k] is not None])), 3) if any(v["archive"][k] is not None for v in V) else None)) for k in ("entries", "nodes", "restores", "expansions", "repeated", "dead_ends", "new_nodes", "dropped", "archive_picks", "local_picks", "no_pool", "mean_entropy")},
                         funnel={k: sum(v["funnel"][k] for v in V) for k in V[0]["funnel"]}, curves_cost={c: np.mean([v["curves_cost"][c]["curve_nodes"] for v in V], 0).round(2).tolist() for c in V[0]["curves_cost"]})
    pairs = {}
    for name in a.pairs:
        x, y = name.split("-")
        if x not in a.arms or y not in a.arms:
            continue
        ks = [k for k in S if k[0] == y and (x,) + k[1:] in S and S[k]["status"] == "COMPLETE" and S[(x,) + k[1:]]["status"] == "COMPLETE"]; row = dict(n=len(ks), contexts=sorted({k[2] for k in ks}))
        for m in keys:
            d = [S[(x,) + k[1:]][m] - S[k][m] for k in ks if S[(x,) + k[1:]][m] is not None and S[k][m] is not None]; row[m] = boot(d); row[m + "_wins"] = [sum(v > 0 for v in d), sum(v == 0 for v in d), sum(v < 0 for v in d)]
        for gi, g in enumerate(GRID):
            row[f"nodes@{int(g * 100)}%"] = boot([S[(x,) + k[1:]]["curve_nodes"][gi] - S[k]["curve_nodes"][gi] for k in ks]); row[f"trans@{int(g * 100)}%"] = boot([S[(x,) + k[1:]]["curve_trans"][gi] - S[k]["curve_trans"][gi] for k in ks])
        for c in [str(c) for c in a.restore_cost if c]:
            row[f"nodes_cost{c}"] = boot([S[(x,) + k[1:]]["curves_cost"][c]["nodes"] - S[k]["curves_cost"][c]["nodes"] for k in ks]); row[f"auc_nodes_cost{c}"] = boot([S[(x,) + k[1:]]["curves_cost"][c]["auc_nodes"] - S[k]["curves_cost"][c]["auc_nodes"] for k in ks])
        for n in ("tool_tip", "flat_to_standing", "new_node"):
            ft = lambda v: v["first"].get(n) if v["first"].get(n) is not None else v["budget"]
            row[f"first_{n}"] = boot([ft(S[(x,) + k[1:]]) - ft(S[k]) for k in ks]); row[f"any_{n}"] = [round(float(np.mean([S[(x,) + k[1:]]["first"].get(n) is not None for k in ks])), 3), round(float(np.mean([S[k]["first"].get(n) is not None for k in ks])), 3)] if ks else None
        pairs[name] = row
    out = dict(n_sessions=len(S), complete=sum(v["status"] == "COMPLETE" for v in S.values()), partial=sum(v["status"] != "COMPLETE" for v in S.values()), arms=arms, paired=pairs,
               sessions={"|".join(map(str, k)): {kk: vv for kk, vv in v.items() if kk not in ("curve_nodes", "curve_trans", "curves_cost")} for k, v in S.items()}, curves={"|".join(map(str, k)): dict(nodes=v["curve_nodes"], trans=v["curve_trans"]) for k, v in S.items()})
    Path(a.out).write_text(json.dumps(out, indent=1)); print(json.dumps(dict(n=len(S), complete=out["complete"], arms={k: {m: v[m] for m in ("sessions", "partial", "nodes", "transitions", "tool_tips", "fixture_tips", "flat_to_standing", "restores_in_budget", "scenes_wall_cut")} for k, v in arms.items()}, paired={k: {m: v[m] for m in ("n", "nodes", "transitions", "tool_tips", "flat_to_standing")} for k, v in pairs.items()})))


if __name__ == "__main__":
    main()
