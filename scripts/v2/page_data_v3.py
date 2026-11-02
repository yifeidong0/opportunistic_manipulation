"""Page data of the final Phase 2.8 page: artifacts/cross-object-2-8/data/v3.json, from finished runs of split v3 only. --media also copies the mosaic and renders clips of locked test trials.  python scripts/v2/page_data_v3.py [--media]"""
import argparse, collections, glob, json, math, os, shutil, subprocess
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--media", action="store_true"); a = ap.parse_args(); ROOT = Path("artifacts/cross-object-2-8"); S = json.load(open("docs/cross_object_2_8b/SPLIT_V3.json")); Fz = json.load(open("docs/cross_object_2_8b/FROZEN_V3.json")); FT = json.load(open("docs/cross_object_2_8b/FINAL_TABLES.json")); PH = json.load(open(ROOT / "data/photos.json")); KEEP = set(S["train"] + S["dev_exposed"])
def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / 2 / n) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return [round(100 * (c - h), 1), round(100 * (c + h), 1)]
def load(root):
    D = {}
    for f in glob.glob(f"{root}/*/*/*/eval.json"):
        p = f.split("/")
        if p[-3] in KEEP:
            for x in json.load(open(f))["trials"]:
                D[(p[-4], p[-3], p[-2], x["goal"], x["k"])] = x
    return D
RUNS = dict(o1="results/oplay28b/dev/o1", h="results/oplay28c/dev/h", w="results/oplay28c/dev/w", p="results/oplay28c/dev/p", f_rand="results/oplay28b/dev/f_rand"); T = {r: load(p) for r, p in RUNS.items()}; dev = {}
for r, D in T.items():
    V = {k: x for k, x in D.items() if not x["invalid_start"]}; row = dict(invalid=len(D) - len(V), lost=sum(x["reason"] == "cube_lost" for x in V.values()))
    for g in ("train", "exposed"):
        Q = {k: x for k, x in V.items() if k[0] == g}; ks = sum(bool(x["success30"]) for x in Q.values()); row[g] = dict(k=ks, n=len(Q), ci=wilson(ks, len(Q)), by_goal={h: [sum(bool(x["success30"]) for k, x in Q.items() if k[3] == h), sum(1 for k in Q if k[3] == h)] for h in ("yaw90", "yaw180", "reorient")})
    dev[r] = row
tax = collections.Counter()
for k in sorted(set(T["h"]) & set(T["o1"])):
    x, y = T["h"][k], T["o1"][k]
    if x["invalid_start"] or y["invalid_start"]:
        continue
    p, q = bool(x["success30"]), bool(y["success30"]); tax[(k[3], "both succeed" if p and q else "only ours" if p else "only simulator: ranking gap" if q else "neither: proposals or physics")] += 1
st = collections.defaultdict(lambda: [0, 0])
for f in glob.glob("results/oplay28c/stress/frozen/*/*/*/eval.json"):
    sc = f.split("/")[-4]
    for x in json.load(open(f))["trials"]:
        if not x["invalid_start"]:
            st[sc][0] += bool(x["success30"]); st[sc][1] += 1
def J(p):
    return json.load(open(p)) if os.path.exists(p) else None
wm = {n: dict(train=J(f"{r}/{n}_train.json"), exposed=J(f"{r}/{n}_exposed.json")) for n, r in (("a", "results/oplay28c/wm/eval"), ("a0", "results/oplay28b/wm/eval"))}
wm = {n: {s: (v["regimes"] if v else None) for s, v in d.items()} for n, d in wm.items()}
sh = {n: (lambda d: d and dict(regret=d["regret"], random=d["regret_random"], states=d["states"], top3=d.get("top3")))(J(f"results/oplay28c/wm/shadow_{n}.json")) for n in ("a", "a0")}
def sub(run, names):
    t = FT[run]["test"]["by_object"]; k = sum(t[n][0] for n in names if n in t); m = sum(t[n][1] for n in names if n in t); return dict(k=k, n=m, ci=wilson(k, m), objects=sum(n in t for n in names), of=len(names))
first = [n for n, o in S["test_origin"].items() if o.startswith("first")]; second = [n for n, o in S["test_origin"].items() if o.startswith("second")]; origin = {r: dict(first=sub(r, first), second=sub(r, second)) for r in ("ours", "b0")}
OB = []; pm = {o["name"]: o for o in PH["objects"]}
for g, L in (("train", S["train"]), ("test", S["test"]), ("development", S["dev_exposed"])):
    for n in L:
        o = pm[n]; OB.append(dict(src=o["src"], name=n, group=g, extents=o["extents"], mass=o["mass"], pieces=o["pieces"], origin=S["test_origin"].get(n), kind=S["test_kind"].get(n), result=FT["ours"].get(g, {}).get("by_object", {}).get(n), by_goal={q: FT["ours"].get(g, {}).get("by_object_goal", {}).get(f"{n}|{q}") for q in ("yaw90", "yaw180", "reorient")}))
RM = [dict(src=pm[n]["src"], name=n, was=pm[n]["group"], pieces=pm[n]["pieces"]) for n in S["removed"]]
TL = [dict(t, test=FT["ours"]["test"]["by_tool"].get(t["name"]), train=FT["ours"]["train"]["by_tool"].get(t["name"])) for t in PH["tools"]]
pr = dict(ticks=0, pairs=0)
for f in glob.glob("results/oplay28c/play/a/*/*/ds/index.json"):
    pr["ticks"] += sum(e["n_ticks"] for e in json.load(open(f))["episodes"]); pr["pairs"] += 1
fs = J("results/oplay28c/mosaic/force_stats.json"); mm = J("results/oplay28c/mosaic/qualitative_manifest.json"); mos = mm and dict(warning=mm["warning"], fps=mm["fps"], panels=[dict(name=p_["panel"], kind=p_["kind"], clips=len(p_["clips"]), short=p_["short"], frames=p_["frames"], file=f"assets/mosaic/panel_{i}.mp4") for i, p_ in enumerate(mm["panels"])])
prev = J("docs/cross_object_2_8b/FINAL_TABLES_V2.json")
out = dict(final=FT, origin=origin, dev=dev, taxonomy={f"{k[0]}|{k[1]}": v for k, v in tax.items()}, stress=dict(st), wm=wm, regret=sh, objects=OB, removed=RM, tools=TL, data=dict(play=pr), mosaic=mos, force_stats=fs, counts=dict(train=len(S["train"]), test=len(S["test"]), development=len(S["dev_exposed"]), first=len(first), second=len(second)), provenance=dict(split="docs/cross_object_2_8b/SPLIT_V3.json", frozen="docs/cross_object_2_8b/FROZEN_V3.json", source_commit="f3ed1ac", checkpoint=Fz["checkpoint"], pom=Fz["pom"]), previous=prev and dict(test={k: prev["ours"]["test"][k] for k in ("k", "n", "rate")}, train={k: prev["ours"]["train"][k] for k in ("k", "n", "rate")}))
if a.media:
    from opportunistic_play.reporting.mosaic import eligible, render_panel
    (ROOT / "assets/mosaic").mkdir(parents=True, exist_ok=True); (ROOT / "assets/videos").mkdir(parents=True, exist_ok=True)
    for i in range(9):
        shutil.copy(f"results/oplay28c/mosaic/web/panel_{i}.mp4", ROOT / f"assets/mosaic/panel_{i}.mp4")
    for src, dst in (("mosaic_1080", "overall_3x3"), ("mosaic_forces_1080", "overall_3x3_forces")):
        shutil.copy(f"results/oplay28c/mosaic/{src}.mp4", ROOT / f"assets/mosaic/{dst}.mp4")
        if os.path.getsize(ROOT / f"assets/mosaic/{dst}.mp4") > 14e6:          # one published file may hold 15 MB
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"results/oplay28c/mosaic/{src}.mp4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "30", "-preset", "veryfast", str(ROOT / f"assets/mosaic/{dst}.mp4")], check=True)
    P = eligible("results/oplay28c/final/ours/test", "test"); clips = []; used = set(); i = 0
    for g in ("yaw90", "yaw180", "reorient"):
        for want, q in ((True, 2), (False, 1)):
            for c in sorted([x for x in P if x["goal"] == g and x["ok"] == want], key=lambda x: x["seed_id"]):
                if q == 0:
                    break
                if c["obj"] in used:
                    continue
                used.add(c["obj"]); q -= 1; t = next(x for x in json.load(open(c["file"]))["trials"] if x["trial"] == c["trial"]); f = ROOT / f"assets/videos/v3_{i:02d}.mp4"; render_panel(dict(name=str(i), kind="test", clips=[c], short=0), str(f), W=960, H=540); clips.append(dict(src=f"assets/videos/v3_{i:02d}.mp4", obj=c["obj"], tool=c["tool"], goal=g, ok=want, th0=round(t["th0_deg"]), th=round(t["th_final_deg"]), reason=t["reason"])); i += 1
    out["clips"] = clips
elif (ROOT / "data/v3.json").exists():
    out["clips"] = json.load(open(ROOT / "data/v3.json")).get("clips", [])
(ROOT / "data/v3.json").write_text(json.dumps(out)); print({k: (v["train"]["k"], v["train"]["n"], v["exposed"]["k"], v["exposed"]["n"]) for k, v in dev.items()}, origin)
