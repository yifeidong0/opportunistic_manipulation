"""oct29 clips: pick the runs worth watching from the results on disk, write render jobs, and the report's video section.

  python scripts/crt/oct29_videos.py jobs jobs/oct29_v.txt     # render jobs (scripts/crt/render_student.py) for clips not yet rendered
  python scripts/crt/oct29_videos.py md                        # docs/oct29/videos.md (only clips that exist)

Picks (every clip is a held-out start of a finished run; success clips show the first successful held-out start, failure
clips the first failed one, and the caption says which):
  strategies  per task, the best run of each resource level (R0-R4, any proposer) with >= 1/12, preferring designs
  designs     each automatically proposed design with >= 6/12 whose effector + fixture types differ from every hand-made
              student of that task (a new strategy)
  boundary    hand-picked contrasts along the sweeps (grasp vs size, stop vs friction, ball, the thinnest flippable plate)
  control     H4: three contrasts (1 cm pose bias with a stop / with a grasped bar; pose noise without a fixture)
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
    # boundary: hand-picked contrasts along the sweeps (success shows a successful start, failure a failed one)
    for t, s, want, why in (("box_tip__s080_m05", "jaw_table", True, "a box that fits the 8.9 cm jaw is grasped and turned"),
                            ("box_tip__s100_m05", "jaw_table", False, "the benchmark box is too wide to grasp: the gripper alone fails"),
                            ("box_tip__s100_m01", "push_stop", True, "low friction (pair 0.30): tipping over the stop (pooled over 3 seeds 20/36)"),
                            ("box_tip__s100_m01", "spatula_table", False, "low friction (pair 0.30), seed 0: the spatula fails in every start, yet seeds 1-2 reach 12/12 each, so this is a run-level failure, not a friction boundary"),
                            ("ball_stairs__h20", "push_table", False, "even 2 cm steps: the push jams the rolling ball"),
                            ("ball_stairs__h20", "rod_rails", True, "2 cm steps: rod + rails, the one ball success in the sweep")):
        r = AN.held(t, s, "goal_s0")
        if r is None or r["n"] == 0:
            continue
        st = first(t, s, "goal_s0", want)
        if st is not None:
            P.append(dict(group="boundary", task=t, student=s, run="goal_s0", start=st, ok=want,
                          cap="%s with %s — held-out %d/12 (goal reached with any force %d): %s; shown: a %s held-out start (%d)" % (
                              AN.TASKS[t]["desc"], STUDENTS[s]["label"], r["k"], r["goal"], why, "successful" if want else "FAILED", st)))
    for t in ("plate_flip__t16", "plate_flip__t32", "plate_flip__t50"):      # the thinnest plate any student flips
        for s in ("jaw_table", "push_table", "spatula_table", "push_stop"):
            r = AN.held(t, s, "goal_s0")
            if r and r["n"] and r["k"] >= 3 and first(t, s, "goal_s0", True) is not None:
                st = first(t, s, "goal_s0", True)
                P.append(dict(group="boundary", task=t, student=s, run="goal_s0", start=st, ok=True,
                              cap="%s with %s — held-out %d/12: the thinnest plate a student flips; shown: a successful start (%d)" % (AN.TASKS[t]["desc"], STUDENTS[s]["label"], r["k"], st)))
                break
        else:
            continue
        break
    # H4: three contrasts (systematic vs random error, with and without a passive stop)
    for t, s, cond in (("box_tip", "push_stop", "bias_1cm"), ("bar_insert", "jaw_table", "bias_1cm"), ("box_tip", "spatula_table", "obs_5mm")):
        pc = AN.jl(AN.RUNS / t / s / "goal_s0" / "perturb_ctl.json")
        if not pc or cond not in pc["perturbations"]:
            continue
        R = pc["perturbations"][cond]["rollouts"]; want_fail = pc["perturbations"][cond]["k"] < 6
        x = next((r for r in R if r["success"] != want_fail), R[0])
        P.append(dict(group="control", task=t, student=s, run="goal_s0", start=x["k"], ok=x["success"], degrade=cond,
                      cap="%s — %s, the same plan with %s (%d/12 vs nominal %d/12); shown: held-out start %d, %s" % (
                          AN.SHORT[t], STUDENTS[s]["label"], {"bias_1cm": "the seen object position 1 cm off", "obs_5mm": "pose noise 5 mm / 3° per control step"}[cond],
                          pc["perturbations"][cond]["k"], pc["perturbations"]["none"]["k"], x["k"], "success" if x["success"] else "FAILED")))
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
    P, seen = [], set()
    for p in picks():                                   # one clip per (run, start, condition), first group wins
        if clip_path(p) not in seen:
            seen.add(clip_path(p)); P.append(p)
    MEDIA.mkdir(parents=True, exist_ok=True)
    (REPO / "results" / "crt" / "oct29").mkdir(parents=True, exist_ok=True)
    (REPO / "results" / "crt" / "oct29" / "videos.json").write_text(json.dumps(P, indent=1))
    if sys.argv[1] == "jobs":
        L = []
        for p in P:
            out = clip_path(p)
            if out.exists():
                continue
            nm = "o9rv_" + out.stem[:90].replace(".", "_")
            script = "render_toolchange.py" if p["student"].startswith("toolbox_") else "render_student.py"     # tool changes: own renderer
            L.append("%s 5G -- python scripts/crt/%s results/crt/runs/%s/%s/%s --start %d --out %s%s" % (
                nm, script, p["task"], p["student"], p["run"], p["start"], out.relative_to(REPO), " --degrade " + p["degrade"] if p.get("degrade") else ""))
        jf = Path(sys.argv[2]); rerun = 0                # a job that ran and left no clip (failed) is re-queued under a new name
        old = set(jf.read_text().split("\n")) if jf.exists() else set()
        done = set((jf.parent / (jf.name + ".done")).read_text().split()) if (jf.parent / (jf.name + ".done")).exists() else set()
        with open(jf, "a") as fh:
            for l in L:
                if l in old and l.split()[0] in done:
                    l = l.replace(l.split()[0], l.split()[0] + "_r", 1); rerun += 1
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
