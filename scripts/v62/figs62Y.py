"""Fixture-assisted flips of small, complex-shaped objects, 10 zoomed key frames each (user 12-04 14:1x; look of
method_figs_62/4_contact_skills/pair5_X06_030_fork/fixture_flip_slide_t1024: figs62L "zoom" style, object + held tool + gripper fingers large and
centred, fixture and nearby table slab kept). Render-only replay of logged rollouts; backdrop walls moved away (no shadow band); one fixed camera,
table slab and crop per flip (union of the per-frame focus boxes). Flips were found on the logs: a decision with tool contact in which the object
rotates while touching the fixture (fixture contact in >= 40 % of its rotating ticks), its support face changes, it stays on the table, and the
episode succeeds. Key frames: 10 ticks evenly spaced from 6 ticks before the first tool contact to 8 ticks after the object last rotates faster
than 0.3 rad/s. Output ~/Documents/KTH/method_figs_62/2_flip_keyframes/fixflip<n>_<cell>_<task>_root<r>_d<decision>/ (+ _white), provenance.jsonl.
  env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v62/figs62Y.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs62L as F
import figs62N as N

CK = "results/phase_6_1/checks/"
FLIPS = [  # (record, decision, note)
    (CK + "SEL64_SEL_F62m_s0/s64small@step8/056g2_T07/reorient/W61/root_982012.json", 7, "rhino toy (T07), tennis ball g2, step fixture; ours F62m seed 0 (Table IV selection run); episode success"),
    (CK + "D61_L300/ood_tool/042g0_T08/reorient/W61/root_900003.json", 3, "triceratops toy (T08), adjustable wrench (unseen tool); Phase 6.1 model D61_L300; episode success"),
    (CK + "SEL64_SEL_F62m_s0/s64small@step8/037g4_T04/reorient/W61/root_982009.json", 5, "toy boat (T04), scissors g4, step fixture; ours F62m seed 0 (Table IV selection run); episode success"),
    (CK + "E16h1_F62m_s1/ood_object/030g0_X06/reorient/W61/root_943057.json", 33, "bunny rattle (X06, unseen object), fork g0; ours F62m seed 1 (Table I); episode success"),
    (CK + "SEL64_SEL_F62m_s1/s64small@step8/073-bg3_N06/repose/W61/root_982023.json", 1, "padlock (N06), toy brick g3, step fixture; ours F62m seed 1 (Table IV selection run); episode success"),
]


def main():
    for n, (j, d, note) in enumerate(FLIPS, 1):
        if len(sys.argv) > 1 and str(n) not in sys.argv[1].split(","):
            continue
        r, L = F.load_eval(j); dec = np.asarray(L["decision"]).astype(int); t = np.where(dec == d)[0]; J = np.asarray(L["agg_J"], float)
        con = t[J[t, 0] > 0]; s0 = max(int(t[0]), int(con[0]) - 6) if len(con) else int(t[0])
        w = np.linalg.norm(np.asarray(L["cube_w"], float)[t], axis=1); mv = t[w > 0.3]
        e = min(int(t[-1]), int(mv[-1]) + 8) if len(mv) else int(t[-1]); ticks = np.unique(np.linspace(s0, e, 10).round().astype(int))
        D = F.OUT / "2_flip_keyframes" / f"fixflip{n}_{Path(j).parents[2].name}_{r['task']}_root{r['root']}_d{d}"
        S = F.scene_of_eval(r)
        try:
            N.hide_backdrops(S)
            S.I["fingers"] = set().union(*[{int(x) for x in np.asarray(l.per_scene_id).reshape(-1)} for l in S.u.agent.robot.get_links() if l.name in ("left_finger", "right_finger")])
            kt = int(mv[len(mv) // 2]) if len(mv) else int(ticks[len(ticks) // 2])
            obj = np.asarray(L["cube_p"][kt], float); tl = np.asarray(L["tool_p"][kt], float); tgt = 0.65 * obj + 0.35 * tl; tgt[2] = max(float(tgt[2]), 0.02)
            S.from_log(L, kt); az = S.best_az(tgt, [0, 25, 50, 75, 100, 125, 150], 32, 0.42)
            slab = F.slab_around(obj, r["scene"], 0.12, S.edge_y); ub = None
            for i in ticks:
                S.from_log(L, int(i)); _, Pw, seg, _ = S.shoot(tgt, az, 32, 0.42); o = np.asarray(L["cube_p"][int(i)], float); near = np.linalg.norm(Pw - o, axis=-1) < 0.12
                fing = np.isin(seg, list(S.I["fingers"]))                                    # pinch point: the two finger pads
                b = F.zoom_box(np.isin(seg, list(S.I["cube"])) | fing | (np.isin(seg, list(S.I["tool"])) & near), 1.3, 800)
                ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
            w_, h_ = ub[2] - ub[0], ub[3] - ub[1]                                                 # keep 4:3
            if w_ < 4 / 3 * h_:
                c = (ub[0] + ub[2]) / 2; w_ = 4 / 3 * h_; ub = (int(max(0, c - w_ / 2)), ub[1], int(min(F.W, c + w_ / 2)), ub[3])
            fixed = dict(tgt=tgt, slab=slab, box=ub)
            for m, i in enumerate(ticks, 1):
                F.render_eval_tick(S, r, L, int(i), D / f"frame{m:02d}_t{int(i)}.png", "zoom", j,
                                   dict(part="fixture-assisted flip key frames (zoom)", flip=n, frame=m, of=len(ticks), note=note, camera_fixed_over_frames=True), az=az, el=32, dist=0.42, fixed=fixed)
                print(D.name, m, flush=True)
        finally:
            S.close()


def full(n, every=8):
    """whole episode of flip n, one frame every `every` ticks, same zoom look; fixed camera, crop = union over all frames."""
    j, d, note = FLIPS[n - 1]; r, L = F.load_eval(j); T = len(L["decision"]); dec = np.asarray(L["decision"]).astype(int)
    ticks = sorted(set(range(0, T, every)) | {T - 1}); D = F.OUT / "2_flip_keyframes" / f"fixflip{n}_full_episode_every{every}"
    S = F.scene_of_eval(r)
    try:
        N.hide_backdrops(S)
        S.I["fingers"] = set().union(*[{int(x) for x in np.asarray(l.per_scene_id).reshape(-1)} for l in S.u.agent.robot.get_links() if l.name in ("left_finger", "right_finger")])
        P = np.asarray(L["cube_p"], float); obj = 0.5 * (P.min(0) + P.max(0)); tl = np.asarray(L["tool_p"][T // 2], float)
        tgt = 0.75 * obj + 0.25 * tl; tgt[2] = max(float(tgt[2]), 0.02); dist = 0.42 + float(np.ptp(P[:, :2], 0).max())
        kt = int(np.where(dec == d)[0][len(np.where(dec == d)[0]) // 2]); S.from_log(L, kt); az = S.best_az(tgt, [0, 25, 50, 75, 100, 125, 150], 32, dist)
        slab = F.slab_around(obj, r["scene"], 0.12 + float(np.ptp(P[:, :2], 0).max()) / 2, S.edge_y); ub = None
        for i in ticks:
            S.from_log(L, int(i)); _, Pw, seg, _ = S.shoot(tgt, az, 32, dist); o = P[int(i)]; near = np.linalg.norm(Pw - o, axis=-1) < 0.12
            b = F.zoom_box(np.isin(seg, list(S.I["cube"])) | np.isin(seg, list(S.I["fingers"])) | (np.isin(seg, list(S.I["tool"])) & near), 1.3, 800)
            if b is not None:
                ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
        w_, h_ = ub[2] - ub[0], ub[3] - ub[1]
        if w_ < 4 / 3 * h_:
            c = (ub[0] + ub[2]) / 2; w_ = 4 / 3 * h_; ub = (int(max(0, c - w_ / 2)), ub[1], int(min(F.W, c + w_ / 2)), ub[3])
        fixed = dict(tgt=tgt, slab=slab, box=ub)
        for m, i in enumerate(ticks, 1):
            fam = str(L["family"][int(i)]); dd = int(dec[int(i)])
            F.render_eval_tick(S, r, L, int(i), D / f"frame{m:02d}_t{int(i):03d}_d{dd}_{fam}.png", "zoom", j,
                               dict(part="fixture-assisted flip, whole episode", flip=n, frame=m, of=len(ticks), note=note, camera_fixed_over_frames=True), az=az, el=32, dist=dist, fixed=fixed)
            print(D.name, m, flush=True)
    finally:
        S.close()


def robot_view(n, ticks, az=150, el=32):
    """chosen ticks of flip n with the WHOLE robot in view (same viewing direction as the full-episode frames, camera pulled back),
    whole uniform table (backdrops hidden), crop on robot + tool + object + fixture; transparent PNG only (user 12-04 15:0x)."""
    j, d, note = FLIPS[n - 1]; r, L = F.load_eval(j); D = F.OUT / "2_flip_keyframes" / f"fixflip{n}_full_episode_every8" / "with_robot"
    S = F.scene_of_eval(r)
    try:
        N.hide_backdrops(S)
        for i in ticks:
            S.from_log(L, int(i)); obj = np.asarray(L["cube_p"][int(i)], float); base = np.array([-0.56, 0.0, 0.25])
            tgt = 0.5 * (obj + base); rgb, Pw, seg, cam = S.shoot(tgt, az, el, 1.6)
            keep = S.mask(seg, Pw, ["robot", "tool", "cube", "fix"]); alpha = keep | np.isin(seg, list(S.I["table"]))
            ys, xs = np.where(keep); box = (max(xs.min() - 80, 0), max(ys.min() - 80, 0), min(xs.max() + 80, F.W), min(ys.max() + 80, F.H))
            dec = int(L["decision"][int(i)]); fam = str(L["family"][int(i)]); out = D / f"t{int(i):03d}_d{dec}_{fam}_robot.png"
            F.save(F.finish(rgb, alpha, box), out, white=False)
            F.prov(dict(image=str(out.relative_to(F.OUT)), source=j, tick=int(i), sim_time_s=round(int(i) * 0.1, 1), decision=dec, family=fam, camera=cam,
                        part="fixture-assisted flip, whole robot view", note=note))
            print(out, flush=True)
    finally:
        S.close()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("robot:"):
        _, n, t = sys.argv[1].split(":"); robot_view(int(n), [int(x) for x in t.split(",")])
    elif len(sys.argv) > 1 and sys.argv[1].startswith("full:"):
        full(int(sys.argv[1].split(":")[1]))
    else:
        main()
