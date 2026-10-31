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
    M["final"] = {}
    for d in sorted((RES / "final").glob("*")) if (RES / "final").exists() else []:
        c = cells(d)
        if c:
            M["final"][d.name] = dict(train=table(c, set(sp["train"])), test=table(c, set(sp["test"])), cells=len(c), plan_ms=sum(v["plan_ms"] for v in c.values()) / len(c))
    rl = REPO / "docs" / "cross_object_2_8" / "RUN_LOG.md"; M["log"] = [[c.strip() for c in ln.strip().strip("|").split("|", 1)] for ln in rl.read_text().splitlines() if ln.startswith("| ") and ln[2:4].isdigit()]
    DATA.mkdir(parents=True, exist_ok=True); dump_json(M, DATA / "metrics.json"); print("aggregated: dev", list(M["dev"]), "final", list(M["final"]), "models", list(M["models"]), "pom", list(M["pom"]))
    return M


if __name__ == "__main__":
    aggregate()
