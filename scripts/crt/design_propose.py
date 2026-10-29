"""Design proposals for the oct29 design experiment (bdex.crt.design): rule, random and language-model proposers.

  python scripts/crt/design_propose.py prompts            # results/crt/design/prompts.jsonl (llm_geom + llm_named per task)
  python scripts/crt/design_propose.py rules              # results/crt/design/<task>/{roles,random}_<i>.json
  python scripts/crt/design_propose.py collect FILE.jsonl --tag q3   # LLM outputs -> results/crt/design/<task>/<arm>_q3_<i>.json
  python scripts/crt/design_propose.py jobs OUT.txt [--screen | --full TOPK]   # job lines for scripts/guard/queue.py

The language model (scripts/crt/design_llm.py, a separate env) gets for each task: the task and scene, the object's
geometry, start and goal, the teacher's physics description (bdex.crt.teacher_physics.text: constraints, transitions, hand
wrench and force redistribution), the effector library (llm_geom: geometry only; llm_named: geometry and names) and the
fixture types with parameter ranges; it returns N_DESIGNS designs as JSON. Every design, from any proposer, is then screened
by the same search, LP and transition validation (plan.py --screen-only) and the best TOPK per proposer planned in full.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

from bdex.crt import design as DS
from bdex.crt import teacher_physics as TP
from bdex.crt.tasks import TASKS
from bdex.gct.objects import REPO, load_object

OUT = REPO / "results" / "crt" / "design"
BASE = ["box_tip", "box_flip", "box_turn_air", "ball_stairs", "tile_slot", "bar_insert", "plate_flip"]
N_DESIGNS = 6
N_SCREEN = 3                # designs per task and proposer that are screened (equal budget); the best-screened one is planned in full
ARMS = ("roles", "random", "llm_geom", "llm_named")

SYSTEM = """You design how a simple robot reproduces a manipulation that a human hand demonstrated. The robot is a 7-DoF arm
that carries ONE end-effector from a fixed list. You may also place up to two passive fixtures (static blocks fixed on the
surface before the task starts). The robot can only push, pivot, slide or (with the gripper) grasp the object; the object
moves only through contact. Choose the end-effector and the fixtures (type and numeric parameters) so that the robot can bring
the object from its start to the goal. A physics simulator later checks every design you propose; you only propose
candidates. Think about which contact roles the hand played (support, pivot, drive, guide, holding the object in the air)
and which of them the end-effector or a fixture can take over. Answer with JSON only."""


def _f(x, n=3):
    return [round(float(v), n) for v in np.asarray(x).ravel()]


def scene_text(task):
    T = TASKS[task]; obj = load_object(T["object"]); g = T["goal"]
    lo, hi, c, zb = DS.footprint(task, obj)
    if obj.radius is not None:
        shape = "sphere, diameter %.1f cm" % (200 * obj.radius)
    else:
        shape = "box %.1f x %.1f x %.1f cm (x by y by z at the start)" % tuple(100 * np.asarray(obj.extents))
    L = ["Task: %s." % T["desc"],
         "World frame: metres; x points away from the robot (the robot base is at x = -0.56), y to the robot's left, z up; "
         "the table is z = 0.",
         "Object: %s, mass %.2f kg, friction coefficient %.2f." % (shape, obj.mass, obj.mu),
         "Start: resting with its centre at (%.3f, %.3f, %.3f); footprint x %.3f..%.3f, y %.3f..%.3f, resting on a surface at "
         "z = %.3f." % (*np.round(c, 3), lo[0], hi[0], lo[1], hi[1], zb)]
    gl = []
    if "up" in g:
        gl.append("the object's body axis %s must point up (within 15 deg)" % _f(g["up"], 0))
    if "center" in g:
        gl.append("its centre within %.0f cm of (%.3f, %.3f)" % (100 * g["radius"], *g["center"]))
    if "z_min" in g:
        gl.append("its centre at least %.3f m high and x >= %.2f" % (g["z_min"], g["x_min"]))
    if "y_max" in g:
        gl.append("its centre at y <= %.3f with x in %s and z <= %.3f (inside the second slot)" % (g["y_max"], _f(g["x_range"]), g["z_max"]))
    elif "z_max" in g:
        gl.append("its centre at most %.3f m high" % g["z_max"])
    if "on_top" in g:
        gl.append("lying on top of the platform (centre height between %.2f and %.2f) with x in %s" % (g["on_top"], g["on_top"] + 0.03, _f(g["x_range"])))
    L.append("Goal: " + "; ".join(gl) + "; at rest, without pressing on it with more than 80 N.")
    if T["fixtures"]:
        L.append("Scene fixtures already present (axis-aligned boxes, centre and half sizes):")
        for f in T["fixtures"]:
            L.append("  %s: centre %s, half sizes %s" % (f["name"], _f(f["center"]), _f(f["half"])))
    else:
        L.append("Scene: an open table, nothing else.")
    return "\n".join(L)


def library_text(named, lib=DS.BASE_LIB):
    L = ["End-effectors (pick one by its id):"]
    for e in lib:
        L.append("  %s%s: %s" % (e, " (%s)" % DS.EFF_NAMES[e] if named else "", DS.EFF_GEOM[e] if e in DS.EFF_GEOM else DS.ycb_geometry(e)))
    L.append("Fixture types (0, 1 or 2 fixtures; each one is an axis-aligned block standing on the surface the object rests on):")
    for t, R in DS.FIXTURE_RANGES.items():
        L.append("  %s: %s; offset %.3f..%.3f m, height %.3f..%.3f m, length %.2f..%.2f m" % (t, DS.FIXTURE_DESC[t], *R["offset"], *R["height"], *R["length"]))
    L.append("Fixture parameters, in a frame centred on the object's start footprint with the world axes: anchor [x, y] - its larger "
             "component picks the side of the footprint the fixture stands at (+x far side, -x near side (robot side), +y left, -y right) "
             "and the other component (m) shifts the fixture along that side; offset - gap (m) between the object's footprint edge and "
             "the fixture face (for rail_pair: the gap on each side of the lane, and anchor gives the lane direction); height (m) above "
             "the support surface; length (m) along the side (rail_pair: along the lane).")
    return "\n".join(L)


def prompt(task, named, lib=DS.BASE_LIB):
    D = TP.describe_teacher(task)
    demo = TP.text(D, task)
    eg = {"designs": [{"effector_id": "E2", "fixtures": [{"type": "stop", "anchor": [1.0, 0.0], "offset": 0.002, "height": 0.012, "length": 0.3}],
                       "rationale": "one sentence: which contact role each element takes over"}]}
    user = "\n\n".join([
        scene_text(task),
        "Human demonstration, physics description (object frame = the object's body frame, which equals the world frame at the "
        "start; pr = progress 0..1; 'carriers' = which environment body carries the object's weight; 'env weight share' = the "
        "fraction of the object's weight the environment carries; roles: support, pivot (rotating about a contact), guide, drive):\n" + demo,
        library_text(named, lib),
        "Propose %d different designs, the most promising first. Reply with one JSON object of exactly this form and nothing "
        "else:\n%s" % (N_DESIGNS, json.dumps(eg))])
    return dict(task=task, arm="llm_named" if named else "llm_geom", system=SYSTEM, user=user)


def parse(text):
    """The designs list from a model reply (the last JSON object holding 'designs'), or (None, error)."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    cands = [m.start() for m in re.finditer(r"\{", text)]
    for st in cands:
        depth = 0
        for i in range(st, len(text)):
            depth += text[i] == "{"; depth -= text[i] == "}"
            if depth == 0:
                try:
                    d = json.loads(text[st:i + 1])
                except json.JSONDecodeError:
                    break
                if isinstance(d, dict) and isinstance(d.get("designs"), list):
                    return d["designs"], None
                break
    # item-level fallback (same for every model): the outer object is malformed (e.g. a bracket mismatch at the end), so
    # every balanced {...} that holds an "effector_id" is parsed on its own; collect() counts these replies as recovered
    items = []
    for m in re.finditer(r'\{\s*"effector_id"', text):
        depth = 0
        for i in range(m.start(), len(text)):
            depth += text[i] == "{"; depth -= text[i] == "}"
            if depth == 0:
                try:
                    items.append(json.loads(text[m.start():i + 1]))
                except json.JSONDecodeError:
                    pass
                break
    if items:
        return items, "recovered"
    return None, "no JSON object with a 'designs' list"


def write_design(task, arm, i, d, extra=None):
    p = OUT / task / ("%s_%d.json" % (arm, i)); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dict(id="%s_%d" % (arm, i), task=task, proposer=arm, **d, **(extra or {})), indent=1))
    return p


def valid(task, d, obj):
    dd, notes = DS.clean(d)
    if dd is None:
        return None, notes
    try:
        DS.build_fixtures(task, dd, obj)
    except ValueError as e:
        return None, notes + [str(e)]
    return dd, notes


def cmd_rules():
    for task in BASE:
        obj = load_object(TASKS[task]["object"]); D = TP.describe_teacher(task)
        for i, d in enumerate(DS.propose_roles(task, D, obj, N_DESIGNS)):
            dd, notes = valid(task, d, obj)
            if dd is not None:
                write_design(task, "roles", i, dd, dict(notes=notes))
        k, seed = 0, 0
        while k < N_DESIGNS:                            # uniform draws, invalid ones redrawn (random is always valid)
            for d in DS.propose_random(task, 1, seed):
                dd, notes = valid(task, d, obj)
                if dd is not None:
                    write_design(task, "random", k, dd, dict(notes=notes, draw=seed)); k += 1
            seed += 1
        print(task, "roles", len(list((OUT / task).glob("roles_*.json"))), "random", k)


def cmd_collect(files, tag):
    """tag (e.g. q3, q25): appended to the proposer name, so the designs of different models are kept apart."""
    stats = {}
    for f in files:
        for line in open(f):
            r = json.loads(line)
            task, arm = r["task"], r["arm"] + ("_" + tag if tag else ""); obj = load_object(TASKS[task]["object"])
            designs, err = parse(r.get("raw", ""))
            st = stats.setdefault("%s|%s" % (task, arm), dict(parsed=designs is not None, recovered=err == "recovered", n=0, valid=0, repaired=0, errors=[],
                                                               model=r.get("model"), gen_s=r.get("gen_s"), tokens=r.get("tokens"), forced=r.get("forced_answer")))
            if designs is None:
                st["errors"].append(err); continue
            for d in designs[:N_DESIGNS]:
                st["n"] += 1
                dd, notes = valid(task, d if isinstance(d, dict) else {}, obj)
                if dd is None:
                    st["errors"].append("; ".join(notes)); continue
                st["valid"] += 1; st["repaired"] += bool(notes)
                write_design(task, arm, st["valid"] - 1, dd, dict(notes=notes, model=r.get("model")))
    (OUT / ("llm_validity%s.json" % ("_" + tag if tag else ""))).write_text(json.dumps(stats, indent=1))
    for k, v in stats.items():
        print(k, "parsed", v["parsed"], "valid %d/%d" % (v["valid"], v["n"]), "repaired", v["repaired"], v["errors"][:2])


def screen_scores(task):
    out = {}
    for d in (REPO / "results" / "crt" / "runs" / task).glob("*/goal_s0_screen/screen.json"):
        s = json.loads(d.read_text()); out[d.parent.parent.name] = s["score"]
    return out


def cmd_jobs(path, screen, topk, prefix, arms):
    lines = []
    for task in BASE:
        files = sorted((OUT / task).glob("*.json"))
        if screen:
            for f in files:
                did = f.stem
                if json.loads(f.read_text()).get("proposer") not in arms:
                    continue
                lines.append("%s_%s_%s 6G -- python scripts/crt/plan.py --task %s --student d_%s --design %s --arm goal --seed 0 --workers 4 "
                             "--k-seq 4 --tag _screen --screen-only" % (prefix, task, did, task, did, f.relative_to(REPO)))
        else:                                           # only once all N_SCREEN designs of (task, proposer) are screened
            sc = screen_scores(task)
            for arm in arms:
                ids = ["d_%s_%d" % (arm, i) for i in range(N_SCREEN) if (OUT / task / ("%s_%d.json" % (arm, i))).exists()]
                if not ids or any(k not in sc for k in ids):
                    continue
                cand = sorted([(sc[k], -int(k.rsplit("_", 1)[1]), k) for k in ids], reverse=True)[:topk]
                for v, _, k in cand:
                    if v < 0:
                        continue
                    f = OUT / task / (k[2:] + ".json")
                    lines.append("%s_%s_%s 6G -- python scripts/crt/plan.py --task %s --student %s --design %s --arm goal --seed 0 --pop 16 "
                                 "--iters 5 --workers 4 --heldout 12 --k-seq 4" % (prefix, task, k, task, k, f.relative_to(REPO)))
    old = set(l.split()[0] for l in Path(path).read_text().splitlines() if l.strip() and not l.startswith("#")) if Path(path).exists() else set()
    new = [l for l in lines if l.split()[0] not in old]
    with open(path, "a") as fh:
        fh.write("".join(l + "\n" for l in new))
    print(len(new), "new jobs ->", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prompts", "rules", "collect", "jobs"]); ap.add_argument("files", nargs="*")
    ap.add_argument("--screen", action="store_true"); ap.add_argument("--full", type=int, default=0)
    ap.add_argument("--prefix", default="dz"); ap.add_argument("--arms", default=",".join(ARMS)); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    if a.cmd == "prompts":                               # --tag ycb: the extended library (E1-E5 + YCB tools Y1-Y9)
        OUT.mkdir(parents=True, exist_ok=True)
        lib = DS.FULL_LIB if a.tag == "ycb" else DS.BASE_LIB
        fn = OUT / ("prompts_ycb.jsonl" if a.tag == "ycb" else "prompts.jsonl")
        with open(fn, "w") as fh:
            for task in BASE:
                for named in (False, True):
                    fh.write(json.dumps(prompt(task, named, lib)) + "\n")
        print("prompts ->", fn)
    elif a.cmd == "rules":
        cmd_rules()
    elif a.cmd == "collect":
        cmd_collect(a.files, a.tag)
    else:
        cmd_jobs(a.files[0], a.screen, a.full, a.prefix, a.arms.split(","))
