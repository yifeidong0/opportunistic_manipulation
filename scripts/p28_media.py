"""Clips for the page from finished cells of a run with video: python scripts/p28_media.py results/oplay28/final/ours_s0 [--per-section N]. Measured trials only. Showcase: successes spread over objects, tools and goals, reorientations with fixture contact first.
Failures: one per failure type and object. Each clip = simulator view + goal / current object panel, converted for the web with a poster. Keeps earlier entries (the scripted demonstration)."""
import argparse, glob, json, random
from pathlib import Path
from opportunistic_play.reporting.build_site import poster, web_video
from opportunistic_play.reporting.eval_video import render
ap = argparse.ArgumentParser(); ap.add_argument("root"); ap.add_argument("--show", type=int, default=30); ap.add_argument("--fail", type=int, default=12); ap.add_argument("--contacts", type=int, default=8); a = ap.parse_args(); site = Path("artifacts/cross-object-2-8"); out = site / "assets" / "videos"; out.mkdir(parents=True, exist_ok=True); S = json.load(open("docs/cross_object_2_8/SPLIT.json"))
short = lambda s: s.replace("ycb_", "").split("_", 1)[1].replace("_", " "); T = []
for f in sorted(glob.glob(f"{a.root}/*/*/eval.json")):
    o, e = f.split("/")[-3:-1]
    for t in json.load(open(f))["trials"]:
        if t.get("video") and Path(t["video"]).exists() and not t["invalid_start"]:
            T.append(dict(dir=Path(f).parent, obj=o, tool=e, trial=t["trial"], goal=t["goal"], ok=bool(t["success30"]), held=bool(t["success30"]) and t["th_final_deg"] <= 30, t=t["t_success30"], env=t["env_ticks"], reason=t["reason"], th0=t["th0_deg"], best=t["th_best_deg"], final=t["th_final_deg"], sealed=o in S["test"], nc=t["no_contact_success"]))
print(len(T), "trials with video", flush=True); rng = random.Random(0); rng.shuffle(T)


def spread(pool, n):
    seen = {}; out_ = []
    for key in (lambda x: (x["obj"], x["goal"]), lambda x: x["obj"], lambda x: None):
        for x in pool:
            if len(out_) >= n:
                return out_
            k = key(x)
            if x not in out_ and seen.get(k, 0) < (1 if k is not None else 99):
                out_.append(x); seen[k] = seen.get(k, 0) + 1
    return out_


def clip(x, tag):
    name = f"{Path(a.root).name}_{x['obj']}_{x['tool']}_{x['trial']:02d}"; pv = x["dir"] / "video" / f"trial{x['trial']:02d}_{x['goal']}_panel.mp4"
    if not pv.exists():
        render(x["dir"], x["trial"], pv)
    w = web_video(pv, out / f"{name}.mp4", max_w=860)
    if not w:
        return None
    p = poster(w, out / f"{name}.jpg", t=1.0); g = dict(yaw90="yaw 90", yaw180="yaw 180", reorient="reorient")[x["goal"]]; st = f"success at tick {x['t']}" if x["ok"] else (x["reason"] or "out of time").replace("cube_lost", "object lost"); return dict(src=f"assets/videos/{w.name}", poster=f"assets/videos/{p.name}" if p else None, tag=tag, cap=f"{'sealed: ' if x['sealed'] else ''}{short(x['obj'])}, {short(x['tool'])}, {g}: {st}" + (f", fixture contact {x['env']} ticks" if x["env"] else "") + ("" if x["ok"] else f", best {x['best']:.0f} deg"))


Ok = [x for x in T if x["ok"] and x["held"] and (x["t"] or 0) >= 16 and not x["nc"]]; Bad = [x for x in T if not x["ok"]]; Pass = [x for x in T if x["ok"] and not x["held"]]; M = json.load(open(site / "data" / "media.json")) if (site / "data" / "media.json").exists() else {}
sh = spread(sorted(Ok, key=lambda x: (not x["sealed"], x["goal"] != "reorient")), a.show); M["showcase"] = [c for c in (clip(x, "OURS") for x in sh) if c]; print("showcase", len(M["showcase"]), flush=True)
con = spread([x for x in Ok if x["env"] > 3 and x not in sh], a.contacts // 2) + spread([x for x in Ok if x["goal"] == "reorient" and x not in sh and x["env"] <= 3], a.contacts - a.contacts // 2); old = [c for c in M.get("contacts", []) if c.get("tag") == "scripted"]; M["contacts"] = old + [c for c in (clip(x, "OURS") for x in con) if c]
fa = spread([x for x in Bad if x["reason"]], a.fail // 2) + spread([x for x in Bad if not x["reason"]], a.fail // 3) + spread(Pass, a.fail - a.fail // 2 - a.fail // 3); M["failures"] = [c for c in (clip(x, "failure" if not x["ok"] else "left goal") for x in fa) if c]; print("failures", len(M["failures"]), flush=True); json.dump(M, open(site / "data" / "media.json", "w"), indent=0)
