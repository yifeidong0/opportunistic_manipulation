"""Re-classify the stored teacher demonstrations' contact roles with the students' code path, without new simulation.

  python scripts/crt/relabel_teachers.py [task ...] [--video]          (default: every teacher in results/crt/teachers)

Per teacher: each hand contact's body velocity from the finger link's pose track (forward kinematics of the recorded palm
pose + finger joints in demo.npz, bdex.crt.teacher.hand_velocities), the object's from its recorded poses, both with the one
estimator of bdex.crt.modes (track_velocity); states and roles from modes.track_contacts, as for a student trace. Rewrites
contacts.json (+ body, vb, wb, power per contact) and the phases in teacher.json; the originals are kept once as
contacts.json.v1 / teacher.json.v1 (a rerun starts again from the .v1 files). Prints the coarse phase signatures and
teacher_info(task)["types"] before -> after. --video: re-render teacher.mp4 from the stored demonstration (no simulation), so
its role overlay shows the relabelled roles.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plan import TEACH, teacher_info, teacher_summary  # noqa: E402

from bdex.crt.hand import HandKin  # noqa: E402
from bdex.crt.modes import phases, sig_str, signature, stored_frames, to_json, track_contacts  # noqa: E402
from bdex.crt.tasks import TASKS  # noqa: E402
from bdex.crt.teacher import hand_velocities  # noqa: E402
from bdex.gct.objects import load_object  # noqa: E402


def fmt(ps):
    return " | ".join(sig_str(s) for s in ps) or "-"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("tasks", nargs="*"); ap.add_argument("--video", action="store_true")
    a = ap.parse_args()
    tasks = a.tasks or [t for t in TASKS if (TEACH / t / "contacts.json").exists()]
    kin = HandKin()
    for task in tasks:
        d = TEACH / task
        c1, t1 = d / "contacts.json.v1", d / "teacher.json.v1"
        if t1.exists() and t1.stat().st_mtime < (d / "demo.npz").stat().st_mtime:      # backups of an older demonstration
            for b_ in (c1, t1):                                                         # (re-recorded teacher): set aside
                b_.rename(b_.with_name(b_.name + ".superseded"))
        cts0 = json.loads((c1 if c1.exists() else d / "contacts.json").read_text())
        tj = json.loads((t1 if t1.exists() else d / "teacher.json").read_text())
        z = np.load(d / "demo.npz"); t = z["t"].astype(float); obj = load_object(TASKS[task]["object"])
        before = teacher_summary(z, cts0)
        hv = hand_velocities(z, cts0, kin)
        dist = np.array([c["link_dist"] for fr in hv for c in fr if "link_dist" in c and c["body"] != "palm"] or [np.nan])   # palm: no segment
        cl = track_contacts(t, z["p"].astype(float), z["q"].astype(float), stored_frames(hv), obj)
        sig0, sig1 = [signature(c) for c in cts0], [signature(c) for c in cl]
        for f_, b_ in ((d / "contacts.json", c1), (d / "teacher.json", t1)):
            if not b_.exists():
                shutil.copy2(f_, b_)
        (d / "contacts.json").write_text(json.dumps([[to_json(c) for c in fr] for fr in cl]))
        ph = phases(t, sig1, poses=(z["p"], z["q"]))
        for p in ph:
            p["sig"] = [list(s) for s in p["sig"]]; p["label"] = sig_str([tuple(s) for s in p["sig"]])
        tj["phases"] = ph
        tj["roles"] = ("relabelled by scripts/crt/relabel_teachers.py: object and hand-link velocities from the recorded poses with "
                       "the students' estimator (bdex.crt.modes.track_contacts); v1 roles in contacts.json.v1 / teacher.json.v1")
        (d / "teacher.json").write_text(json.dumps(tj, indent=1, default=float))
        after = teacher_info(task)                          # plan.py's path: stored vb + the shared helper
        n_manip = sum(1 for fr in cts0 for c in fr if c["group"] == "manip")
        ch = sum(1 for f0, f1 in zip(cts0, cl) for c0, c1_ in zip([c for c in f0 if c["group"] == "manip"], [c for c in f1 if c["group"] == "manip"]) if c0["role"] != c1_["role"])
        tp = lambda S: sum(1 for s in S if ("table", "pivot") in s)
        print("=" * 100)
        print("%s  (teacher %s, %d frames)" % (task, "valid" if tj["eval"]["success"] else "NOT valid (goal not reached)", len(t)))
        print("  hand contacts: %d (finger %d); finger link reconstruction: contact point to link segment median %.1f mm, 95%% %.1f mm, max %.1f mm"
              % (n_manip, len(dist), 1000 * np.median(dist), 1000 * np.percentile(dist, 95), 1000 * np.max(dist)))
        print("  hand contact roles changed: %d of %d; frames with table:pivot %d -> %d" % (ch, n_manip, tp(sig0), tp(sig1)))
        print("  phase signatures before: " + fmt(before["phase_sigs"]))
        print("  phase signatures after : " + fmt(after["phase_sigs"]))
        print("  types before -> after  : %s -> %s" % (before["types"], after["types"]))
        print("  teacher.json phases    : " + " | ".join("%.2f-%.2f %s" % (p["t0"], p["t1"], p["label"]) for p in ph))
        assert [tuple(s) for s in after["phase_sigs"]] == [tuple(s) for s in teacher_summary(z, cl)["phase_sigs"]]
        if a.video and (d / "teacher.mp4").exists():
            from make_teacher import video
            video(task)                                     # the role text in the clip comes from contacts.json


if __name__ == "__main__":
    main()
