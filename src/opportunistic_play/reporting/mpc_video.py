"""Side-by-side planner video for one recorded skill-MPC trial: simulator clip (left, one frame per tick), goal and current cube,
and the animated planning plot (right): realised error-to-goal so far, at each decision the fan of all proposals' predicted error
curves coloured by cost, the picked proposal (blue) with its executed window, previously executed proposals faded, and the sorted
proposal costs. Everything comes from eval.json (th_hist, q_hist, q_goal, video) and candidate_traces.json (recorded decisions).
  python -m opportunistic_play.reporting.mpc_video results/oplay21/mpc_plots_v/skill_big/013_apple 11 [out.mp4]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from opportunistic_play.common import wxyz_to_R
from opportunistic_play.objects import BoxObject
from opportunistic_play.reporting.eval_video import _cube_poly

DT = 0.1
LABEL = dict(skill_big="skill-MPC · big model", hyb_big="hybrid (model + template) · big model", skill_oracle="oracle selector (closed-loop simulation)")
BG, INK, INK2, LINE, PICK, PAST, GOOD, SHADE = "#ffffff", "#1b1f23", "#4a5157", "#d9dddb", "#2a6f97", "#9cc3dc", "#2e8b57", "#2a6f97"


def _ramp(t):
    a, b = np.array([0xa8, 0x55, 0x0a]), np.array([0xf5, 0xd2, 0x8a])
    return tuple((a + (b - a) * float(t)) / 255.0)


def render(eval_dir: Path, trial: int, out: Path | None = None, fps: int = 8, freeze: int = 6, policy: str | None = None):
    import imageio, matplotlib
    matplotlib.use("Agg"); import matplotlib.pyplot as plt
    e = json.loads((eval_dir / "eval.json").read_text()); t = next(x for x in e["trials"] if x["trial"] == trial)
    traces = json.loads((eval_dir / "candidate_traces.json").read_text()); tr = next((x for x in traces if x["trial"] == trial), None)
    if tr is None or "video" not in t:
        raise SystemExit("trial has no recorded decisions / video")
    decs = [d for d in tr["decisions"] if "tick" in d]
    policy = policy or eval_dir.parent.name; oracle = policy == "skill_oracle"; eff = eval_dir.name.split("_", 1)[-1].replace("_", " ")
    obj = BoxObject([0.057] * 3)
    frames = imageio.mimread(t["video"], memtest=False); ve = int(t.get("video_every", 1)); q = np.array(t["q_hist"]); th = np.array(t["th_hist"])
    Rg = wxyz_to_R(t["q_goal"]).as_matrix(); T = len(th) - 1; H = max((len(c["th_pred"]) for d in decs for c in d["candidates"] if c.get("th_pred")), default=30)
    Tx = (max(T, 120) + H) * DT
    out = out or eval_dir / "video" / f"trial{trial:02d}_{t['goal_class']}_mpc.mp4"
    writer = imageio.get_writer(out, fps=fps, codec="libx264", quality=7); h, w = frames[0].shape[:2]
    status = "success at tick %d" % t["t_success30"] if t.get("success30") else ("failed" + (f" · {t['reason']}" if t.get("reason") else ""))

    def panel(k, replan):
        fig = plt.figure(figsize=(7.6, h / 100), dpi=100); fig.patch.set_facecolor(BG)
        # goal / current cubes
        for pos, Rm, lab, txt in ((0.55, Rg, "goal", ""), (0.08, wxyz_to_R(q[k]).as_matrix(), "current", f"{th[k]:.0f}° to goal")):
            ax = fig.add_axes([0.0, pos, 0.21, 0.36], projection="3d"); ax.set_axis_off(); ax.set_facecolor(BG)
            _cube_poly(ax, Rm, obj); ax.set_xlim(-0.04, 0.04); ax.set_ylim(-0.04, 0.04); ax.set_zlim(-0.04, 0.04); ax.view_init(elev=28, azim=-55)
            fig.text(0.105, pos + 0.345, lab, color=INK2, ha="center", fontsize=9)
            if txt:
                fig.text(0.105, pos - 0.02, txt, color=INK, ha="center", fontsize=10, family="monospace")
        fig.text(0.26, 0.955, f"{LABEL.get(policy, policy)} · {eff} · {t['goal_class']} · {status}", color=INK2, fontsize=9, va="center")
        # current decision
        cur = None; past = []
        for d in decs:
            if d["tick"] <= k:
                past.append(cur) if cur is not None else None; cur = d
        ax = fig.add_axes([0.30, 0.17, 0.49, 0.70]); ax.set_facecolor(BG)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(LINE)
        ax.set_xlim(0, Tx); ax.set_ylim(0, 185); ax.set_yticks([0, 60, 120, 180]); ax.set_yticklabels(["0°", "60°", "120°", "180°"])
        ax.tick_params(colors=INK2, labelsize=8, length=0); ax.grid(axis="y", color=LINE, lw=0.8); ax.set_xlabel("simulated time (s)", color=INK2, fontsize=8)
        ax.axhline(30, color=GOOD, ls="--", lw=1); ax.text(Tx, 33, "success ≤ 30°", color=GOOD, fontsize=7, ha="right")
        for d in past:                                          # earlier executed proposals, faded
            c = d["candidates"][d["k"]]
            if c.get("th_pred"):
                sh = max(0, (d.get("ticks") or 0) - (d.get("core_ticks") or 0)); x = (d["tick"] + sh + np.arange(len(c["th_pred"]))) * DT
                ax.plot(x, np.minimum(180, c["th_pred"]), color=PAST, lw=1.2)
        intent = ""
        if cur is not None:
            d = cur; c0 = d["candidates"]; J = np.array([c["J"] for c in c0]); order = np.argsort(J); rank = np.empty(len(J), int); rank[order] = np.arange(len(J))
            te = d.get("tick_end"); te = T if te is None else te
            ax.axvspan(d["tick"] * DT, min(k, te) * DT, color=SHADE, alpha=0.10, lw=0)
            sh = max(0, (d.get("ticks") or 0) - (d.get("core_ticks") or 0)) if k >= te else 0
            if k < te and d.get("ticks") is not None and d.get("core_ticks") is not None:
                sh = max(0, d["ticks"] - d["core_ticks"])
            for i, c in enumerate(c0):
                if not c.get("th_pred") or i == d["k"]:
                    continue
                x = (d["tick"] + sh + np.arange(len(c["th_pred"]))) * DT
                ax.plot(x, np.minimum(180, c["th_pred"]), color=_ramp(rank[i] / max(1, len(J) - 1)), lw=0.9, alpha=0.9)
            cp = c0[d["k"]]
            if cp.get("th_pred"):
                x = (d["tick"] + sh + np.arange(len(cp["th_pred"]))) * DT; ax.plot(x, np.minimum(180, cp["th_pred"]), color=PICK, lw=2.4)
            ax.plot([d["tick"] * DT], [d["th_now"]], "o", color=INK, ms=5)
            end = d.get("end") if k >= te else None
            intent = f"intention: {cp['family'].replace('_', ' ')} · J {cp['J']:.2f} (best of {len(J)}) · running {((min(k, te) - d['tick']) * DT):.1f} s" + (f" · ended: {end}" if end else "")
            # cost strip
            ax2 = fig.add_axes([0.84, 0.17, 0.15, 0.70]); ax2.set_facecolor(BG); ax2.set_axis_off()
            ax2.bar(np.arange(len(J)), J[order], color=[PICK if order[r] == d["k"] else _ramp(r / max(1, len(J) - 1)) for r in range(len(J))], width=0.85)
            ax2.set_ylim(0, J.max() * 1.08 or 1); ax2.set_xlim(-0.6, len(J) - 0.4)
            fig.text(0.915, 0.89, "proposal costs J, sorted", color=INK2, fontsize=7.5, ha="center"); fig.text(0.915, 0.13, f"{J.min():.1f} – {J.max():.1f}", color=INK2, fontsize=7.5, ha="center")
        ax.plot(np.arange(k + 1) * DT, th[:k + 1], color=INK, lw=2.0); ax.plot([k * DT], [th[k]], "o", color=INK, ms=4, mfc=BG)
        if replan and cur is not None:
            ax.text(cur["tick"] * DT + 0.15, 170, f"replan: {len(cur['candidates'])} proposals {'simulated' if oracle else 'predicted'}", color=PICK, fontsize=9, fontweight="bold")
        fig.text(0.30, 0.055, f"t = {k * DT:4.1f} s   " + intent, color=INK, fontsize=8.5, family="monospace")
        fig.text(0.30, 0.015, ("oracle: proposal curves are closed-loop outcomes in a simulator copy" if oracle else "proposals: model-predicted error over the contact phase (dark = low cost) · blue = picked · faded = earlier picks"),
                 color=INK2, fontsize=7)
        fig.canvas.draw(); im = np.asarray(fig.canvas.buffer_rgba())[..., :3].copy(); plt.close(fig)
        if im.shape[0] != h:
            import PIL.Image as Image
            im = np.asarray(Image.fromarray(im).resize((int(im.shape[1] * h / im.shape[0]), h)))
        return im

    dticks = {d["tick"] for d in decs}
    for i, fr in enumerate(frames):
        k = min(T, i * ve if ve == 1 else (i + 1) * ve)
        reps = (freeze if k in dticks else 1)
        for r in range(reps):
            writer.append_data(np.concatenate([np.asarray(fr)[..., :3], panel(k, replan=(k in dticks and r < freeze))], 1))
    writer.close(); print(out); return out


if __name__ == "__main__":
    render(Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv) > 3 else None)
