"""oct29 clips: pick the runs worth watching from the results on disk, write render jobs, and the report's video section.

  python scripts/crt/oct29_videos.py jobs jobs/oct29_v.txt     # render jobs (scripts/crt/render_student.py) for clips not yet rendered
  python scripts/crt/oct29_videos.py md                        # docs/oct29/videos.md (only clips that exist)

Picks (every clip is a held-out start of a finished run; success clips show the first successful held-out start, failure
clips the first failed one, and the caption says which):
  strategies  per task, the best run of each resource level (R0-R4, any proposer) with >= 1/12, preferring designs
  designs     each automatically proposed design with >= 6/12 whose effector + fixture types differ from every hand-made
              student of that task (a new strategy)
  boundary    the edges of the sweeps: per student and family, the last success and the first failure along the swept parameter
  control     H4: for each plan re-executed without object feedback, the blind rollout of one start (success or failure)
"""
import json
import sys
from pathlib import Path

from bdex.crt.design import EFF_NAMES
from bdex.crt.student import STUDENTS, TASK_STUDENTS
from bdex.gct.objects import REPO

sys.path.insert(0, str(Path(__file__).parent))
import oct29_analysis as AN  # noqa: E402

MEDIA = REPO / "results" / "crt" / "media" / "oct29"


def rollouts(task, student, run):
    d = AN.jl(AN.RUNS / task / student / run / "heldout.json")
    return [] if d is None else d.get("rollouts", [])


def first(task, student, run, success=True):
    for k, r in enumerate(rollouts(task, student, run)):
        if bool(r.get("success")) == success:
            return k
    return None


def picks():
    P = []
    D = AN.design_rows()
    best, _ = AN.h5(D)
    for key, (k, goal, n, rs) in sorted(best.items()):
        t, rk = key.split("|"); s, run = rs.split("/")
        if k >= 1:
            st = first(t, s, run, True)
            if st is not None:
                P.append(dict(group="strategies", task=t, student=s, run=run, start=st, ok=True,
                              cap="%s, resource level %s: %s — held-out %d/%d, shown: a successful held-out start (%d)" % (AN.SHORT[t], rk, _desc(t, s), k, n, st)))
    for r in D:
        if r["proposer"] == "hand" or r["full"] is None or r["full"]["n"] == 0 or r["full"]["k"] < 6:
            continue
        hand = {(AN.EFF_OF.get(STUDENTS[h]["effector"]), tuple(sorted(_ftype(f) for f in STUDENTS[h]["fixtures"]))) for h in TASK_STUDENTS[r["task"]] if STUDENTS[h]["effector"] != "toolbox"}
        if (r["effector"], tuple(sorted(r["fixtures"]))) in hand:
            continue
        sid = "d_" + r["id"]; st = first(r["task"], sid, "goal_s0", True)
        if st is not None:
            P.append(dict(group="designs", task=r["task"], student=sid, run="goal_s0", start=st, ok=True,
                          cap="%s, design %s by the %s proposer (new strategy): %s — held-out %d/12, shown: a successful start (%d). Proposer's rationale: %s" % (
                              AN.SHORT[r["task"]], r["id"], r["proposer"], _ddesc(r), r["full"]["k"], st, r["rationale"][:200])))
    bnd, _ = AN.boundary()
    fam = {}
    for key, r in bnd.items():
        t, s = key.split("|")
        if r is None or r["n"] == 0:
            continue
        fam.setdefault((t.split("__")[0], s, t.split("__")[1].split("_m")[1] if "_m" in t else ""), []).append((t, r))
    for (base, s, mu), L in fam.items():
        L.sort()
        ok = [x for x in L if x[1]["k"] >= 6]; bad = [x for x in L if x[1]["k"] == 0]
        sel = []
        if ok:
            sel.append((ok[0], True))
        if bad and ok:
            sel.append((bad[0], False))
        for (t, r), good in sel:
            st = first(t, s, "goal_s0", good)
            if st is not None:
                P.append(dict(group="boundary", task=t, student=s, run="goal_s0", start=st, ok=good,
                              cap="%s with %s — held-out %d/12, shown: a %s held-out start (%d)" % (AN.TASKS[t]["desc"], STUDENTS[s]["label"], r["k"],
                                                                                                   "successful" if good else "FAILED", st)))
    ctl, _, _ = AN.h4()
    for key, v in ctl.items():
        t, s, run = key.split("|")
        if "blind" not in v["P"]:
            continue
        pc = AN.jl(AN.RUNS / t / s / run / "perturb_ctl.json")
        R = pc["perturbations"]["blind"]["rollouts"]; k = next((x["k"] for x in R if not x["success"]), R[0]["k"]); ok = R[[x["k"] for x in R].index(k)]["success"]
        P.append(dict(group="control", task=t, student=s, run=run, start=k, ok=ok, degrade="blind",
                      cap="%s — %s, the same plan WITHOUT object feedback (blind %d/12 vs nominal %d/12); shown: held-out start %d, %s" % (
                          AN.SHORT[t], STUDENTS[s]["label"], v["P"]["blind"][0], v["P"]["none"][0], k, "success" if ok else "FAILED")))
    return P


def _ftype(n):
    return {"stop_far": "stop", "stop_far2": "stop", "wall_far": "wall", "wall_side": "wall", "rails": "rail_pair"}.get(n, n)


def _desc(t, s):
    if s.startswith("d_"):
        d = AN.jl(REPO / "results" / "crt" / "design" / t / (s[2:] + ".json"))
        return "design %s (%s, %s)" % (s[2:], EFF_NAMES[d["effector_id"]], ", ".join(f["type"] for f in d["fixtures"]) or "no fixture")
    return STUDENTS[s]["label"] if s in STUDENTS else s


def _ddesc(r):
    return "%s + %s" % (EFF_NAMES[r["effector"]], ", ".join(r["fixtures"]) or "no fixture")


def clip_path(p):
    return MEDIA / ("%s__%s__%s__k%d%s.mp4" % (p["task"], p["student"], p["run"], p["start"], "__" + p["degrade"] if p.get("degrade") else ""))


def main():
    P = picks(); MEDIA.mkdir(parents=True, exist_ok=True)
    (REPO / "results" / "crt" / "oct29").mkdir(parents=True, exist_ok=True)
    (REPO / "results" / "crt" / "oct29" / "videos.json").write_text(json.dumps(P, indent=1))
    if sys.argv[1] == "jobs":
        L = []
        for p in P:
            out = clip_path(p)
            if out.exists():
                continue
            nm = "o9rv_" + out.stem[:90].replace(".", "_")
            L.append("%s 5G -- python scripts/crt/render_student.py results/crt/runs/%s/%s/%s --start %d --out %s%s" % (
                nm, p["task"], p["student"], p["run"], p["start"], out.relative_to(REPO), " --degrade " + p["degrade"] if p.get("degrade") else ""))
        old = set(Path(sys.argv[2]).read_text().split("\n")) if Path(sys.argv[2]).exists() else set()
        with open(sys.argv[2], "a") as fh:
            for l in L:
                if l not in old:
                    fh.write(l + "\n")
        print(len(P), "picks,", len(L), "to render")
    else:
        md, n = [], 0
        for g, title in (("strategies", "Strategies per resource level"), ("designs", "New strategies found by the design proposers"),
                         ("boundary", "Boundary sweeps: last success and first failure"), ("control", "H4: the same plan without object feedback")):
            G = [p for p in P if p["group"] == g and clip_path(p).exists()]
            if not G:
                continue
            md.append("**%s**\n" % title)
            for p in G:
                md.append("@video[%s](%s)\n" % (clip_path(p).relative_to(REPO), p["cap"])); n += 1
        (REPO / "docs" / "oct29" / "videos.md").write_text("Left: the MANO teacher (time-scaled; for a boundary variant, which has no teacher, the scene). Right: the student, re-simulated in CPU PhysX with measured contact forces (blue: robot or tool on the object, green: table and fixtures) and its contact-role timeline. Failure clips are labelled FAILED.\n\n" + "\n".join(md) + "\n")
        print(n, "clips in docs/oct29/videos.md")


if __name__ == "__main__":
    main()
