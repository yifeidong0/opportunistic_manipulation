"""Rollout gallery and teacher -> students transfer grids from the CRT runs (student-only clips of the nominal start).
  python scripts/crt/gallery.py select     -> results/crt/gallery.json: gallery runs (about 2/3 successes, 1/3 failures,
                                              diverse effectors and fixtures) and one run per student for each transfer grid
  python scripts/crt/gallery.py render     -> renders the missing student-only clips one after another (run it through the guard)
  python scripts/crt/gallery.py compose    -> results/crt/media/gallery_<k>.mp4, transfer_<task>.mp4, transfer_reel.mp4
A success is a run whose nominal rollout reaches the goal without a force flag and whose held-out success is >= 1/2; a
failure is a run with 0 held-out successes whose nominal rollout fails; its label names the measured reason.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "gct"))
from grid import Clip, card, font, write  # noqa: E402

RUNS = REPO / "results" / "crt" / "runs"; MEDIA = REPO / "results" / "crt" / "media"; SEL = REPO / "results" / "crt" / "gallery.json"
TASK_NAME = dict(box_tip="A1 tip an oversized box 90°", box_flip="A2 turn an oversized box upside down", box_turn_air="A3 box tip (the teacher turns it in the air)",
                 tile_slot="B tile: out of a slot, over, into another", plate_flip="C flip a thin plate on a platform", bar_insert="E stand a bar in a receptacle",
                 ball_stairs="F push a 28 cm ball up two steps")
ARM = dict(goal="goal only", roles="+ roles", subgoals="+ subgoals", traj="+ trajectory", all="all", constraints="+ constraints", wrench="+ wrench",
           transitions="+ transitions", physics="+ physics")
N_SUCC, N_FAIL = 16, 8
OK_C, BAD_C, HEAD_C = (214, 236, 214), (246, 214, 210), (235, 233, 228)


def clip_path(r):
    return MEDIA / f"{r['task']}__{r['student']}__{r['arm']}_s{r['seed']}_student.mp4"


def nominal(r):
    bj = RUNS / r["task"] / r["student"] / f"{r['arm']}_s{r['seed']}" / "best.json"
    return json.loads(bj.read_text()).get("nominal", {}) if bj.exists() else {}


def miss(r, ev):
    """What the measured final state misses, in words."""
    if r["task"] == "ball_stairs" and ev.get("z", 1.0) < 0.2:
        return "the ball did not climb"
    if ev.get("up_err_deg", 0.0) >= 150:
        return "did not turn over"
    if ev.get("up_err_deg", 0.0) > 15:
        return "%.0f° from the goal orientation" % ev["up_err_deg"]
    if "y" in ev:
        return "%.0f cm short of the slot" % (100 * max(0.0, ev["y"] + 0.115))
    if "center_dist" in ev:
        return "%.0f cm from the goal" % (100 * ev["center_dist"])
    return "goal not reached"


def reason(r, nom):
    """Measured failure reason of the nominal rollout, in words."""
    f, ev = nom.get("fail", ""), nom.get("eval", {})
    if f == "unsafe_force":
        return "pressed > 80 N, " + ("goal reached" if nom.get("goal_success") else miss(r, ev))
    if f in ("explosion", "fell"):
        return "object fell off" if f == "fell" else "unstable contact"
    return miss(r, ev)


SHORT = [("closed-jaw pushes", "jaw push"), ("jaw (push + grasp)", "jaw grasp"), ("mounted ", ""), (", 12 mm stop beyond the far side", " + stop"),
         (", 12 mm stop", " + stop"), (", two 12 mm stops (staged)", " + 2 staged stops"), (", open table", ", table"),
         (", corner (far + side wall)", " + corner"), (", wall beyond the far side", " + wall"), (", side rails", " + rails")]


def short(lab):
    for a, b in SHORT:
        lab = lab.replace(a, b)
    return lab


def label(r, nom, ok):
    return "%s %d/%d | %s | %s" % ("SUCCESS" if ok else "FAILURE (%s)" % reason(r, nom), r["succ"], r["n"], short(r["label"]), ARM[r["arm"]])


def select():
    rows = [r for r in json.loads((REPO / "results" / "crt" / "summary.json").read_text()) if r["n"] and r.get("fmt") == "v2"]
    for r in rows:
        r["nom"] = nominal(r); r["ok"] = bool(r["nom"].get("success")) and r["rate"] >= 0.5
        r["bad"] = r["succ"] == 0 and not r["nom"].get("success")
    # successes: the best run per (task, student), then by task to spread effectors and fixtures
    succ, seen = [], set()
    for r in sorted([r for r in rows if r["ok"]], key=lambda r: (-r["rate"], r["arm"] != "goal")):
        if (r["task"], r["student"]) not in seen:
            seen.add((r["task"], r["student"])); succ.append(r)
    for r in sorted([r for r in rows if r["ok"]], key=lambda r: -r["rate"]):        # fill with other arms (different plans)
        if len(succ) >= N_SUCC:
            break
        if r not in succ and r["seq"] not in {s["seq"] for s in succ if (s["task"], s["student"]) == (r["task"], r["student"])}:
            succ.append(r)
    succ = succ[:N_SUCC]
    fail, seen = [], set()                                 # failures: one student per task in turn, at most 2 per task
    order = ["plate_flip", "ball_stairs", "tile_slot", "box_tip", "box_flip", "bar_insert", "box_turn_air"]
    bad = sorted([r for r in rows if r["bad"]], key=lambda r: (r["arm"] != "goal", r["student"]))
    for rnd in range(2):
        for t in order:
            cand = [r for r in bad if r["task"] == t and (t, r["student"]) not in seen]
            cand.sort(key=lambda r: r["student"] in {f["student"] for f in fail})      # a student not shown yet first
            if cand and len(fail) < max(1, len(succ) // 2):
                seen.add((t, cand[0]["student"])); fail.append(cand[0])
    pick = sorted(succ, key=lambda r: r["task"]) + fail
    gal = [dict(task=r["task"], student=r["student"], arm=r["arm"], seed=r["seed"], ok=r["ok"], label=label(r, r["nom"], r["ok"])) for r in pick]
    # transfer grids: per task the teacher and, per student, its best run (success first), or a card when it has no plan
    from bdex.crt.student import TASK_STUDENTS
    allrows = json.loads((REPO / "results" / "crt" / "summary.json").read_text())
    trans = {}
    for t, studs in TASK_STUDENTS.items():
        cells = []
        for st in studs[:8]:
            R = [r for r in rows if r["task"] == t and r["student"] == st]
            if R:
                b = max(R, key=lambda r: (r["ok"], r["rate"], r["grate"], r["arm"] == "goal"))
                cells.append(dict(task=t, student=st, arm=b["arm"], seed=b["seed"], ok=b["ok"], label=label(b, b["nom"], b["ok"])))
            else:
                A = [r for r in allrows if r["task"] == t and r["student"] == st]
                if A:
                    why = "no goal sequence (no grasp)" if all(r.get("n_goal_seqs") == 0 for r in A) else "no plan with feasible contacts"
                    cells.append(dict(task=t, student=st, card=True, ok=False, label="NO PLAN: %s | %s" % (why, short(A[0]["label"]))))
        trans[t] = cells
    SEL.write_text(json.dumps(dict(gallery=gal, transfer=trans), indent=1))
    print("gallery: %d successes, %d failures; transfer cells: %s" % (len(succ), len(fail), {t: len(c) for t, c in trans.items()}))


def render():
    sel = json.loads(SEL.read_text())
    todo = {(c["task"], c["student"], c["arm"], c["seed"]) for c in sel["gallery"] + [c for cs in sel["transfer"].values() for c in cs] if not c.get("card")}
    for t, st, arm, seed in sorted(todo):
        out = clip_path(dict(task=t, student=st, arm=arm, seed=seed)); meta = out.with_suffix(".json")
        if out.exists() and meta.exists() and json.loads(meta.read_text()).get("overlay", 1) >= 2:
            continue
        print("render", t, st, arm, seed, flush=True)
        run = RUNS / t / st / f"{arm}_s{seed}"
        if "stages" in json.loads((run / "best.json").read_text()):         # a toolbox run: stages joined by a tool-change card
            subprocess.run([sys.executable, str(REPO / "scripts/crt/render_toolchange.py"), str(run), "--out", str(out)], check=False)
        else:
            subprocess.run([sys.executable, str(REPO / "scripts/crt/render_student.py"), str(run), "--student-only", "--out", str(out)], check=False)


def grid(cells, cols, cw, ch, title, head=56, lab=28, max_frames=1100, min_rows=1):
    """Labelled grid; label bar green for a success, red for a failure, beige for the teacher; cards for runs without a plan."""
    clips = []
    for c in cells:
        if c.get("card"):
            im = Image.new("RGB", (cw, ch), (60, 58, 54)); d = ImageDraw.Draw(im)
            d.text((16, ch // 2 - 30), "no plan", fill=(255, 255, 255), font=font(28, True))
            d.text((16, ch // 2 + 10), c["label"].split("|")[0].replace("NO PLAN: ", ""), fill=(220, 220, 220), font=font(16))
            clips.append((None, np.asarray(im), c))
        else:
            clips.append((Clip(c["path"], cw, ch), None, c))
    rows = max(min_rows, (len(clips) + cols - 1) // cols); W, H = cols * cw, head + rows * (ch + lab)
    W, H = W + W % 2, H + H % 2                            # H.264 / yuv420p needs even sizes
    n = min(max_frames, max([cl.n for cl, _, _ in clips if cl] or [1]))
    for k in range(n):
        im = Image.new("RGB", (W, H), (250, 250, 248)); d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, head], fill=(29, 28, 25)); d.text((14, 14), title, fill=(255, 255, 255), font=font(22, True))
        for i, (cl, still, c) in enumerate(clips):
            x, y = (i % cols) * cw, head + (i // cols) * (ch + lab)
            im.paste(Image.fromarray(cl.next() if cl else still), (x, y + lab))
            d.rectangle([x, y, x + cw - 2, y + lab], fill=(250, 225, 205) if c.get("teacher") else (OK_C if c["ok"] else BAD_C))
            d.text((x + 6, y + 6), c["label"][:96], fill=(30, 30, 30), font=font(13, bool(c.get("teacher"))))
        yield np.asarray(im)


def compose():
    import imageio.v2 as imageio
    sel = json.loads(SEL.read_text())
    gal = [dict(c, path=clip_path(c)) for c in sel["gallery"] if clip_path(c).exists()]
    order = [c for c in gal if c["ok"]] + [c for c in gal if not c["ok"]]
    mixed = []                                             # interleave: two successes, one failure
    s, f = [c for c in order if c["ok"]], [c for c in order if not c["ok"]]
    while s or f:
        mixed += s[:2] + f[:1]; s, f = s[2:], f[1:]
    outs = []
    for k in range(0, len(mixed), 6):
        out = MEDIA / f"gallery_{k // 6}.mp4"
        write(grid(mixed[k:k + 6], 3, 560, 350, "Student rollouts (nominal start): green = success without a force flag, red = failure and its measured cause"), out)
        outs.append(out); print("wrote", out)
    wr = imageio.get_writer(str(MEDIA / "transfer_reel.mp4"), fps=20, codec="libx264", quality=7, macro_block_size=1)
    for t, cells in sel["transfer"].items():
        tv = REPO / "results" / "crt" / "teachers" / t / "teacher.mp4"
        cs = [c if c.get("card") else dict(c, path=clip_path(c)) for c in cells]
        cs = [c for c in cs if c.get("card") or c["path"].exists()]
        if not tv.exists() or not cs:
            continue
        cells = [dict(path=tv, teacher=True, ok=True, label="TEACHER: simulated MANO hand")] + cs
        title = "%s: one teacher, %d students" % (TASK_NAME[t], len(cs))
        out = MEDIA / f"transfer_{t}.mp4"
        write(grid(cells, 3, 520, 325, title, min_rows=3), out); outs.append(out); print("wrote", out)
        W, H = 3 * 520, 56 + 3 * (325 + 28); H += H % 2                      # every task on the same 3 x 3 canvas
        write(card(TASK_NAME[t], "teacher top left; each other cell is one student's best run", W, H), None, w=wr)
        write(grid(cells, 3, 520, 325, title, min_rows=3), None, w=wr)
    wr.close(); outs.append(MEDIA / "transfer_reel.mp4")
    for o in outs:                                         # web size
        if o.stat().st_size > 4_500_000:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(o), "-vf", "scale='min(1280,iw)':-2", "-c:v", "libx264", "-crf", "30", "-preset", "slow",
                            "-pix_fmt", "yuv420p", "-an", str(o) + ".tmp.mp4"], check=False)
            Path(str(o) + ".tmp.mp4").replace(o)


if __name__ == "__main__":
    dict(select=select, render=render, compose=compose)[sys.argv[1]]()
