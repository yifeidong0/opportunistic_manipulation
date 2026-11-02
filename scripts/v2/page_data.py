"""Page data for the second half of Phase 2.8: artifacts/cross-object-2-8/data/v2.json, from finished runs only. Clips and the object sheet are built with --media.  python scripts/v2/page_data.py [--media]"""
import argparse, collections, glob, json, math, os
from pathlib import Path
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("--media", action="store_true"); a = ap.parse_args(); ROOT = Path("artifacts/cross-object-2-8"); S = json.load(open("docs/cross_object_2_8b/SPLIT_V2.json"))
def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n; d = 1 + z * z / n; c = (p + z * z / 2 / n) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return [round(100 * (c - h)), round(100 * (c + h))]
def load(r):
    D = {}
    for f in glob.glob(f"results/oplay28b/dev/{r}/*/*/*/eval.json"):
        p = f.split("/")
        for x in json.load(open(f))["trials"]:
            D[(p[-4], p[-3], p[-2], x["goal"], x["k"])] = x
    return D
RUNS = [("o1", "Baseline: simulator dynamics + MPC (privileged upper bound)"), ("w_a0", "Ours: world model + MPC"), ("h2_a0", "Ours: world model 75 % + outcome model 25 %"), ("f_hyb_old", "Baseline: previous hybrid, old models"), ("f_rand", "Baseline: random proposal choice")]; dev = {}; T = {r: load(r) for r, _ in RUNS}
for r, lab in RUNS:
    D = T[r]; V = {k: x for k, x in D.items() if not x["invalid_start"]}; row = dict(label=lab, invalid=len(D) - len(V), lost=sum(x["reason"] == "cube_lost" for x in V.values()))
    for g in ("train", "exposed"):
        Q = {k: x for k, x in V.items() if k[0] == g}; ks = sum(bool(x["success30"]) for x in Q.values()); row[g] = dict(k=ks, n=len(Q), ci=wilson(ks, len(Q)), held=sum(bool(x["success30"]) and x["th_final_deg"] <= 30 for x in Q.values()), by_goal={h: [sum(bool(x["success30"]) for k, x in Q.items() if k[3] == h), sum(1 for k in Q if k[3] == h)] for h in ("yaw90", "yaw180", "reorient")})
    dev[r] = row
com = set.intersection(*[{k for k, x in D.items() if not x["invalid_start"]} for D in T.values()]); paired = {r: sum(bool(T[r][k]["success30"]) for k in com) for r, _ in RUNS}
O = collections.defaultdict(dict)
for r, _ in RUNS[:3]:
    for k, x in T[r].items():
        if not x["invalid_start"]:
            e = O[k[1]].setdefault(r, [0, 0]); e[0] += bool(x["success30"]); e[1] += 1
lad = {}; names = dict(a0="Baseline architecture", a1="+ contact-local inputs", a2="+ contact-mode heads", a3="+ 30-tick rollout training", b0="Baseline architecture, play + practice data", c0="+ support-change windows weighted 20 times", b1="Baseline architecture, play + both practice rounds")
for n, lab in names.items():
    rw = dict(label=lab)
    for s in ("train", "exposed"):
        p = f"results/oplay28b/wm/eval/{n}_{s}.json"
        if os.path.exists(p):
            rw[s] = json.load(open(p))["regimes"]
    p = f"results/oplay28b/wm/shadow/{n}.json"
    if os.path.exists(p):
        d = json.load(open(p)); rw["regret"] = d["regret"]; rw["regret_random"] = d["regret_random"]; rw["states"] = d["states"]
    lad[n] = rw
reg = {}
for k in ("tilt", "yaw"):
    p = f"results/oplay28b/wm/shadow_{k}_a0.json"
    if os.path.exists(p):
        d = json.load(open(p)); reg[k] = dict(regret=d["regret"], random=d["regret_random"], states=d["states"])
tax = collections.Counter(); K = sorted(set(T["w_a0"]) & set(T["o1"]))
for k in K:
    x, y = T["w_a0"][k], T["o1"][k]
    if x["invalid_start"] or y["invalid_start"]:
        continue
    p, q = bool(x["success30"]), bool(y["success30"]); tax[(k[3], "both succeed" if p and q else "only ours" if p else "only simulator: ranking gap" if q else "neither: proposals or physics")] += 1
objs = []
for g, L in (("train", S["train"]), ("test", S["test"]), ("development", S["dev_exposed"])):
    for n in L:
        o = S["objects"][n]; objs.append(dict(name=n, group=g, source=o["source"], family=o["family"], extents=[round(1000 * x) for x in o["extents"]], mass=round(1000 * o["mass"]), poses=len(o["poses"]), kind=S.get("test_kind", {}).get(n)))
pr = {}
for n in ("a", "x"):
    t = 0; c = 0
    for f in glob.glob(f"results/oplay28b/play/{n}/*/*/ds/index.json"):
        t += sum(e["n_ticks"] for e in json.load(open(f))["episodes"]); c += 1
    pr[n] = dict(ticks=t, pairs=c)
for n in ("r1", "r2"):
    t = 0; c = 0; e_ = 0
    for f in glob.glob(f"results/oplay28b/practice/{n}/*/*/ds/index.json"):
        d = json.load(open(f)); t += sum(e["n_ticks"] for e in d["episodes"]); e_ += len(d["episodes"]); c += 1
    pr[n] = dict(ticks=t, pairs=c, trajectories=e_)
fin = json.load(open("docs/cross_object_2_8b/FINAL_TABLES.json")) if os.path.exists("docs/cross_object_2_8b/FINAL_TABLES.json") else {}
st = collections.defaultdict(lambda: [0, 0, 0])
for f in glob.glob("results/oplay28b/stress/frozen/*/*/*/eval.json"):
    sc = f.split("/")[-4]
    for x in json.load(open(f))["trials"]:
        if not x["invalid_start"]:
            ok_ = bool(x["success30"]); st[sc][0] += ok_; st[sc][1] += 1; st[sc][2] += ok_ and x["th_final_deg"] <= 30
mos = None
if os.path.exists("results/oplay28b/mosaic/qualitative_manifest.json"):
    mm = json.load(open("results/oplay28b/mosaic/qualitative_manifest.json")); mos = dict(warning=mm["warning"], fps=mm["fps"], panels=[dict(name=p_["panel"], kind=p_["kind"], clips=len(p_["clips"]), short=p_["short"], frames=p_["frames"], file=f"assets/mosaic/panel_{i}.mp4", still=f"assets/mosaic/panel_{i}_first_success.jpg") for i, p_ in enumerate(mm["panels"])])
out = dict(final=fin, stress=dict(st), mosaic=mos, dev=dev, paired=dict(n=len(com), counts=paired), objects=objs, ladder=lad, regret_by_goal=reg, taxonomy={f"{k[0]}|{k[1]}": v for k, v in tax.items()}, data=pr, counts=dict(train=len(S["train"]), test=len(S["test"]), development=len(S["dev_exposed"])), test_status="not run")
if a.media:
    from PIL import Image, ImageDraw, ImageFont
    import trimesh
    from opportunistic_play.objects import GSO_MODELS, YCB_MODELS
    from opportunistic_play.reporting.mosaic import Thumb, eligible, render_panel, FONT, short
    from scipy.spatial.transform import Rotation as R
    Sz = 170; L = S["train"] + S["test"] + S["dev_exposed"]; W = 7; H = int(np.ceil(len(L) / W)); Sh = Image.new("RGB", (W * Sz, H * (Sz + 22)), (250, 250, 248)); d_ = ImageDraw.Draw(Sh); fn = ImageFont.truetype(FONT, 12)
    for i, n in enumerate(L):
        p = (YCB_MODELS if (YCB_MODELS / n).exists() else GSO_MODELS) / n; h = trimesh.load(p / "collision.ply", force="mesh").convex_hull; im = Thumb(h, Sz - 8).draw(R.from_quat(S["objects"][n]["poses"][0]["q_xyzw"]).as_matrix(), bg=(250, 250, 248)); x, y = (i % W) * Sz, (i // W) * (Sz + 22); Sh.paste(im, (x + 4, y)); g = "train" if n in S["train"] else "test" if n in S["test"] else "dev"; d_.text((x + 6, y + Sz - 6), f"{g}: {short(n)[:16]}", font=fn, fill=(40, 45, 50))
    (ROOT / "assets/figures").mkdir(parents=True, exist_ok=True); Sh.save(ROOT / "assets/figures/objects_v2.jpg", quality=88)
    P = eligible("results/oplay28b/dev/v_a0", "dev"); ok = [x for x in P if x["ok"]]; bad = [x for x in P if not x["ok"]]; clips = []; (ROOT / "assets/videos").mkdir(parents=True, exist_ok=True)
    pick = []; seen = collections.Counter()
    for x in sorted(ok, key=lambda x: x["seed_id"]):
        if seen[x["obj"]] < 2:
            pick.append(x); seen[x["obj"]] += 1
    pick = pick[:10] + sorted(bad, key=lambda x: x["seed_id"])[:4]
    for i, c in enumerate(pick):
        g = "train" if c["obj"] in S["train"] else "development"; f = ROOT / f"assets/videos/v2_{i:02d}.mp4"; render_panel(dict(name=str(i), kind=g, clips=[c], short=0), str(f), W=960, H=540); clips.append(dict(src=f"assets/videos/{f.name}", cap=f"{g}: {short(c['obj'])}, held {short(c['tool'])}, {c['goal']}", ok=c["ok"]))
    out["clips"] = clips
elif (ROOT / "data/v2.json").exists():
    out["clips"] = json.load(open(ROOT / "data/v2.json")).get("clips", [])
(ROOT / "data").mkdir(exist_ok=True); (ROOT / "data/v2.json").write_text(json.dumps(out)); print(json.dumps({k: (v["train"]["k"], v["train"]["n"], v["exposed"]["k"], v["exposed"]["n"]) for k, v in dev.items()}), out["paired"], dict(tax), pr)
