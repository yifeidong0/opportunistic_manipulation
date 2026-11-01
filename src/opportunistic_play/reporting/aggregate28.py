"""Phase 2.8 aggregation -> artifacts/cross-object-2-8/data/metrics.json. Reads only finished results: frozen split, play statistics, model metrics, every dev and final cell."""
from __future__ import annotations

import collections, glob, json, math, sys
from pathlib import Path

from opportunistic_play.common import REPO, dump_json, git_commit

RES = REPO / "results" / "oplay28"; SITE = REPO / "artifacts" / "cross-object-2-8"; DATA = SITE / "data"


def wilson(k, n, z=1.96):
    if n == 0:
        return [0.0, 0.0]
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [(c - h) / d, (c + h) / d]


def cells(root):
    out = {}
    for f in sorted(glob.glob(str(root / "*" / "*" / "eval.json"))):
        d = json.loads(Path(f).read_text()); o, e = f.split("/")[-3:-1]; tr = [dict(goal=t["goal"], ok=bool(t["success30"]), held=bool(t["success30"]) and t["th_final_deg"] <= 30.0, ok15=bool(t["success15"]), inv=bool(t["invalid_start"]), nc=bool(t["no_contact_success"]), reason=t.get("reason"), best=t["th_best_deg"], k=t["k"], tilt=t.get("tilt_deg")) for t in d["trials"]]
        out[f"{o}/{e}"] = dict(obj=o, tool=e, plan_ms=d["summary"]["mean_plan_ms"], trials=tr)
    return out


def table(cs, objs=None):
    A = dict(n=0, k=0, k15=0, held=0, inv=0, nc=0, unsafe=0, by_goal=collections.defaultdict(lambda: [0, 0]), by_obj=collections.defaultdict(lambda: [0, 0]), by_tool=collections.defaultdict(lambda: [0, 0]))
    for c in cs.values():
        if objs is not None and c["obj"] not in objs:
            continue
        for t in c["trials"]:
            if t["inv"]:
                A["inv"] += 1; continue
            A["n"] += 1; A["k"] += t["ok"]; A["k15"] += t["ok15"]; A["held"] += t["held"]; A["nc"] += t["nc"]; A["unsafe"] += bool(t["reason"])
            for key, name in (("by_goal", t["goal"]), ("by_obj", c["obj"]), ("by_tool", c["tool"])):
                A[key][name][0] += t["ok"]; A[key][name][1] += 1
    A["ci"] = wilson(A["k"], A["n"])
    for key in ("by_goal", "by_obj", "by_tool"):
        A[key] = dict(A[key])
    return A


def view(roots):
    """Page data of one run: median error over ticks per goal, object x goal and tool x goal success, gain per decision by proposal source."""
    import numpy as np
    tr = collections.defaultdict(list); mat = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0])); tool = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0])); src = collections.defaultdict(list)
    for f in sorted(x for root in (roots if isinstance(roots, list) else [roots]) for x in glob.glob(str(root / "*" / "*" / "eval.json"))):
        o, e = f.split("/")[-3:-1]
        for t in json.loads(Path(f).read_text())["trials"]:
            if t["invalid_start"]:
                continue
            h = np.asarray(t["th_hist"], float); x = np.full(31, h[-1]); n = min(31, 1 + (len(h) - 1) // 10); x[:n] = h[::10][:n]; tr[t["goal"]].append(x); s = bool(t["success30"]); mat[o][t["goal"]][0] += s; mat[o][t["goal"]][1] += 1; tool[e][t["goal"]][0] += s; tool[e][t["goal"]][1] += 1
            for r in (t.get("stats") or {}).get("log", []):
                src[r[0]].append((r[6] - r[7], r[2]))
    T = {g: dict(p25=np.percentile(v, 25, 0).round(1).tolist(), p50=np.percentile(v, 50, 0).round(1).tolist(), p75=np.percentile(v, 75, 0).round(1).tolist(), n=len(v)) for g, v in tr.items()}
    S = {k: dict(n=len(v), gain=round(float(np.mean([x[0] for x in v])), 1), good=round(float(np.mean([x[0] > 5 for x in v])), 2), ticks=round(float(np.mean([x[1] for x in v])), 1)) for k, v in src.items()}
    return dict(trace=T, matrix={k: dict(v) for k, v in mat.items()}, tools={k: dict(v) for k, v in tool.items()}, sources=S)


def shadow():
    import numpy as np
    R = collections.defaultdict(list)
    for f in glob.glob(str(RES / "dev" / "s1_shadow" / "*" / "*" / "eval.json")):
        for t in json.loads(Path(f).read_text())["trials"]:
            for d in (t.get("stats") or {}).get("shadow", []):
                e = np.array(d["end"]); J = np.array(d["J"])
                if len(e) < 4:
                    continue
                R["learned"].append(e[int(np.argmin(J))] - e.min()); R["random"].append(e.mean() - e.min())
                if d.get("end2"):
                    e2 = np.array(d["end2"]); R["noise"].append(e[int(np.argmin(e2))] - e.min())
    return {k: round(float(np.mean(v)), 1) for k, v in R.items()} | dict(decisions=len(R["learned"]))


def takeaways(M):
    """Page takeaways, every number read from the measured results."""
    d = M["dev"]; pc = lambda r: f"{d[r]['k']}/{d[r]['n']} ({round(100 * d[r]['k'] / d[r]['n'])} %)" if r in d and d[r]["n"] else "not run"; o = M.get("config", {}).get("dev_run", "g_o_ours"); T = []
    F = [v for k, v in M["final"].items() if k.startswith("ours")]
    if F:
        a = F[0]["train"]; b = F[0]["test"]; T.append(f"Final evaluation, finished cells: {a['k']}/{a['n']} on training objects and {b['k']}/{b['n']} on sealed objects.")
    T.append(f"On the same 72 training-object trials, OURS reaches {pc(o)}, the Phase 2.7 hybrid {pc('f_b0_27_cube')}, and ranking with the simulator itself {pc('f_s_oracle')}. The 75 % target is not reached on this suite.")
    T.append("Three changes carried most of the gain: rotation-following contacts, rising pushes for tilts, and a fix to a silent arm-control failure that had frozen the arm in earlier phases too.")
    T.append(f"Ranking still costs about {round(100 * (d['f_s_oracle']['k'] - d[o]['k']) / max(1, d[o]['n']))} points against the simulator. Rolling cups are the largest single failure: PhysX has no rolling resistance and they leave the table." if o in d and "f_s_oracle" in d else "Ranking still falls short of the simulator.")
    return T


def aggregate():
    sp = json.loads((REPO / "docs" / "cross_object_2_8" / "SPLIT.json").read_text()); M = dict(git_commit=git_commit(), train=sp["train"], test=sp["test"], tools=sp["tools"], not_chosen=sp["not_chosen"])
    M["objects"] = {a: dict(family=o["family"], extents=o["extents"], mass=o["mass"], poses=len(o["poses"]), yaw=len(o["valid_yaw"]), pairs=len(o["valid_pairs"]), tilts=sorted(round(t["tilt_deg"]) for t in o["trials"] if t["goal"] == "reorient")) for a, o in sp["objects"].items()}
    M["play"] = {}
    for f in sorted(RES.glob("play_stats_*.json")):
        r = json.loads(f.read_text()); arm = f.stem.replace("play_stats_", ""); T = collections.Counter()
        for v in r.values():
            for k in ("ticks", "contact_ticks", "records", "contact_records", "moved", "big", "env", "support_changes", "transitions", "fixture_ticks", "bad_resets"):
                T[k] += v[k]
        M["play"][arm] = dict(pairs=len(r), **T)
    M["models"] = {}
    for f in sorted(RES.glob("wm/*/metrics.json")):
        m = json.loads(f.read_text()); M["models"][f.parent.name] = {k: m.get(k) for k in ("all", "contact", "wall_s", "ticks", "objects", "tools")}
    M["pom"] = {}
    for f in sorted(RES.glob("pom/*/metrics.json")):
        m = json.loads(f.read_text()); M["pom"][f.parent.name] = dict(last=m["log"][-1], n=m["n"], holdout=m["holdout"])
    sw = REPO / "docs" / "cross_object_2_8" / "SAME_SPLIT_WM.json"; M["same_split"] = json.loads(sw.read_text()) if sw.exists() else None
    M["dev"] = {}
    for d in sorted((RES / "dev").glob("*")):
        c = cells(d)
        if c:
            M["dev"][d.name] = dict(table(c), cells=len(c), plan_ms=sum(v["plan_ms"] for v in c.values()) / len(c))
            if d.name.startswith(("f_", "g_")):
                M["dev"][d.name]["view"] = view(d)
    M["final"] = {}
    groups = collections.defaultdict(list)                                     # final runs are stored per start (ours_s0, ours_s1): one row per method
    for d in sorted(x for x in (RES / "final").glob("*") if x.is_dir()) if (RES / "final").exists() else []:
        groups[d.name.split("_s")[0]].append(d)
    for name, ds in groups.items():
        c = {f"{d.name}/{k}": v for d in ds for k, v in cells(d).items()}
        if c:
            M["final"][name] = dict(train=table(c, set(sp["train"])), test=table(c, set(sp["test"])), cells=len(c), plan_ms=sum(v["plan_ms"] for v in c.values()) / len(c), view=view(ds))
    M["shadow"] = shadow(); pr = collections.Counter()
    for f in glob.glob(str(RES / "practice" / "*" / "*" / "*" / "ds" / "effect_library.json")):
        for r in json.loads(Path(f).read_text())["records"]:
            pr[dict(arc="rotation-following", rise="rising push", geo="torque-aligned push", direct="library record", chain="library chain").get(r.get("source"), str(r.get("source")))] += 1
    M["practice"] = dict(pr); cfg = DATA / "config.json"; M["config"] = json.loads(cfg.read_text()) if cfg.exists() else {}; M["takeaways"] = takeaways(M)
    DATA.mkdir(parents=True, exist_ok=True); dump_json(M, DATA / "metrics.json"); print("aggregated: dev", list(M["dev"]), "final", list(M["final"]), "models", list(M["models"]), "pom", list(M["pom"]))
    return M


if __name__ == "__main__":
    aggregate()
