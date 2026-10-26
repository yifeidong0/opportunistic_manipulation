"""Extract the teacher references (DexCanvas demonstrations; the video teacher after scripts/gct/track_ball.py) and plot them.
  python scripts/gct/extract_teachers.py [names...]
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bdex.gct import reference as rf
from bdex.gct.motion import ROT_NAMES, SUPPORT_NAMES, wxyz_to_R

names = sys.argv[1:] or [k for k, v in rf.CATALOG.items() if v["source"] == "dexcanvas"]
for name in names:
    ref, meta = (rf.from_dexcanvas if rf.CATALOG[name]["source"] == "dexcanvas" else rf.from_video)(name)
    rf.save(name, ref, meta)
    t = ref["t"]; Rs = wxyz_to_R(ref["quat"]); ang = np.degrees((Rs * Rs[0].inv()).magnitude())
    m = ref["modes"]
    print(name, "dur %.2f s" % t[-1], "dpos %.3f m" % np.linalg.norm(ref["pos"][-1] - ref["pos"][0]), "zmax %.3f" % ref["pos"][:, 2].max(),
          "angle_end %.0f max %.0f" % (ang[-1], ang.max()), "|F|max %.1f N" % np.linalg.norm(ref["W"][:, :3], axis=1).max(),
          "manip frac %.2f" % ref["manip"].mean(), "support", np.bincount(m[:, 0], minlength=4), "rot", np.bincount(m[:, 2], minlength=3))
    fig, ax = plt.subplots(4, 1, figsize=(7, 7), sharex=True)
    ax[0].plot(t, 100 * (ref["pos"] - ref["pos"][0])); ax[0].set_ylabel("pos - start (cm)"); ax[0].legend(list("xyz"), fontsize=7)
    ax[1].plot(t, ang); ax[1].set_ylabel("rotation from start (deg)")
    ax[2].plot(t, ref["W"][:, :3]); ax[2].set_ylabel("hand force (N)")
    for k, (lab, names_) in enumerate([("support", SUPPORT_NAMES), ("manip", ["off", "on"]), ("rotation", ROT_NAMES)]):
        ax[3].scatter(t, np.full(len(t), k) + 0.0, c=m[:, k], cmap="tab10", vmin=0, vmax=9, s=6)
    ax[3].set_yticks([0, 1, 2]); ax[3].set_yticklabels(["support", "manipulator", "rotation"]); ax[3].set_xlabel("teacher time (s)")
    fig.suptitle("%s: %s" % (name, meta["task"]), fontsize=9); fig.tight_layout(); fig.savefig(rf.TEACHERS / name / "reference.png", dpi=110); plt.close(fig)
