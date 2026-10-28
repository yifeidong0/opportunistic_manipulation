"""Run one teacher program with default (or given) parameters, print the outcome and the role phases, save key frames.
  python scripts/crt/try_teacher.py box_tip [--frames out.png]
"""
import argparse
import json
from pathlib import Path

import numpy as np

from bdex.crt.hand import HandSim
from bdex.crt.modes import phases, sig_str
from bdex.crt.tasks import TASKS
from bdex.crt.teacher import Runner, defaults, param_names, program


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("task"); ap.add_argument("--frames", default=""); ap.add_argument("--x", default="")
    a = ap.parse_args()
    T = TASKS[a.task]; sim = HandSim(T["object"], T["fixtures"], mu_hand=T.get("mu_hand", 1.2), **T.get("hand", {}))
    run = Runner(sim, a.task)
    x = None if not a.x else np.array(json.loads(a.x))
    out = run.run(x, record=True)
    rec = out["rec"]
    print("eval", out["eval"], "goal_err %.2f fmax %.1f N fail %r t %.1f s" % (out["goal_err"], out["fmax"], out["fail"], out["t"]))
    print("placement residuals (cm) at close:", out["placement_cm"])
    for ph in phases(rec["t"], rec["sig"]):
        print("  %.2f-%.2f s  %s" % (ph["t0"], ph["t1"], sig_str(ph["sig"])))
    if a.frames:
        from PIL import Image
        from bdex.crt.render import DemoRenderer
        dr = DemoRenderer(T["object"], T["fixtures"], size=(560, 420))
        c = np.asarray(rec["p"][0]); dr.set_camera(c + np.array([-0.30, -0.42, 0.34]), c + np.array([0.03, 0, 0.04]))
        idx = np.linspace(0, len(rec["t"]) - 1, 8).astype(int)
        ims = [dr.frame(rec, i, label="t %.2f s  phase %d" % (rec["t"][i], rec["phase"][i])) for i in idx]
        W, H = ims[0].size; g = Image.new("RGB", (4 * W, 2 * H))
        for k, im in enumerate(ims):
            g.paste(im, ((k % 4) * W, (k // 4) * H))
        g.save(a.frames); print("wrote", a.frames)


if __name__ == "__main__":
    main()
