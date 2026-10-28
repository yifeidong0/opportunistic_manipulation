"""Job file for a CRT experiment version, in priority order: seed 0 of every task (box tasks first), then seed 1, then
extra box seeds; within a task, student-major so the arms of one (student, seed) cell finish together (matched comparison).
Arms that need a teacher are queued for every task; plan.py exits at once with "no valid teacher" where none reaches the goal.
  python scripts/crt/make_jobs.py v2 > jobs/crt_v2.txt
"""
import sys

from bdex.crt.student import TASK_STUDENTS

ORDER = ["box_tip", "box_flip", "plate_flip", "ball_stairs", "box_turn_air", "tile_slot", "bar_insert"]
ARMS = ["goal", "roles", "subgoals", "traj", "all"]
ROUNDS = [(0, ORDER), (1, ORDER), (2, ["box_tip", "box_flip"])]
ARGS = "--pop 16 --iters 5 --workers 4 --heldout 12 --k-seq 4"


def main():
    ver = sys.argv[1] if len(sys.argv) > 1 else "v2"
    print("# CRT %s: task x student x arm x seed, priority order (see scripts/crt/make_jobs.py)" % ver)
    for seed, tasks in ROUNDS:
        for t in tasks:
            for st in TASK_STUDENTS[t]:
                for a in ARMS:
                    print("c%s_%s_%s_%s_s%d 6G -- python scripts/crt/plan.py --task %s --student %s --arm %s --seed %d %s" % (
                        ver[1:], t, st, a, seed, t, st, a, seed, ARGS))


if __name__ == "__main__":
    main()
