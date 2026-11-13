# Phase 3.9 — instructions (user, 2026-11-14 ≈ 00:30 CET, verbatim, then an English rendering)

> 等现在这个阶段结束之后 我想你今晚自动跑一下下一个阶段，目的是优化在上一个三点八阶段我们的方法。给你更多的自由度去探索不同的 ablation 和参数优化，目的是让整个系统变得更好，表现更好。 像夹爪跟工具之间的相对抓取位姿，尽量的丰富一点。虽然没有夹爪那种相对滑动，但是这个抓取位姿应该是经过优化过的。就像我们之前在某一个阶段做过的一样，三点九阶段，你在之前的三点八方法上面进行优化，至少跑十一个小时。用丰富的视频来帮助我做诊断。 要保留三点八之前的方法里面有效的模块设计，不要给抛弃掉。然后在训练和测试的时候，物体工具还有环境约束需要做充分的domain randomization.

English rendering:
- After Phase 3.8 ends, run the next phase (3.9) automatically tonight. Goal: optimize our Phase 3.8 method.
- More freedom to explore ablations and parameter optimization; the aim is a better-performing overall system.
- Make the gripper–tool relative grasp poses as rich as possible. There is no relative sliding (rigid attachment), but the grasp pose should be optimized, as in an earlier phase.
- Optimize on top of the Phase 3.8 method; run at least 11 hours.
- Use rich videos to support diagnosis.
- Keep the effective module designs of Phase 3.8 and earlier; do not discard them.
- Apply thorough domain randomization of objects, tools and environment constraints (fixtures) in both training and testing.

Standing rules (CLAUDE.md, carried over): guarded jobs only (scripts/guard), ≤ 11 CPU workers, one GPU job, --min-free-gb 14, atomic outputs and disk-based resume, hourly docs in this folder with a timestamp read from the clock, untouched test sets, paired comparisons with denominators, 1.0× videos at native resolution, 3×3 mosaic and 2×3 overview conventions, interesting_results/309 copies, publish pages only when no unit runs.
