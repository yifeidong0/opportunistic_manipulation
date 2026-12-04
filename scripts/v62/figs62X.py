"""Table-edge flips of the long wood block T01 (036_wood_block), 10 key frames each, wide full-scene view (user 12-04 13:4x; same look as
method_figs_62/6_scenes/scene16_table_edge_flip_wide_T01_055_baseball_t198): render-only replay of logged rollouts (no re-simulation),
robot + held tool + object + fixture + the visible table in one uniform colour (crop on robot / tool / object / fixture, table cut at the frame) (backdrop walls moved away), transparent PNGs + white copies,
one fixed camera per flip. Flips were found by scripts on the logs: an eflip (table-edge flip) decision with tool contact in which the object's
upward body axis changed (support-face change) and the object stayed on the table.
Key frames: 10 ticks evenly spaced from 6 ticks before the first tool contact of the decision to 8 ticks after the object last rotates faster than 0.3 rad/s.
Output ~/Documents/KTH/method_figs_62/2_flip_keyframes/edgeflip<n>_<cell>_<task>_root<r>_d<decision>/ ; provenance appended to method_figs_62/provenance.jsonl.
  env P39_CTX=p55 P39_SCALE=1.0 OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v62/figs62X.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs62L as F
import figs62N as N

CK = "results/phase_6_1/checks/"
FLIPS = [  # (record, decision, note); all logged T01 table-edge flips (eflip skill, object starting next to the table edge, support-face change) come from task root 942083 with the baseball tool
    (CK + "E31h1_F62t3_ours_L100_s0/ood_tool/055g0_T01/repose/W61/root_942083.json", 26, "ours (counterfactual-play data, L100, seed 0); episode success"),
    (CK + "E31h1_F62t3_cov_L300_s0/ood_tool/055g0_T01/repose/W61/root_942083.json", 41, "coverage-play model, L300, seed 0; same task, different rollout"),
    (CK + "E31h1_F62t3_ours_L300_s0/ood_tool/055g0_T01/repose/W61/root_942083.json", 19, "ours (counterfactual-play data, L300, seed 0); same task, different rollout"),
]


def main():
    for n, (j, d, note) in enumerate(FLIPS, 1):
        r, L = F.load_eval(j); dec = np.asarray(L["decision"]).astype(int); t = np.where(dec == d)[0]; J = np.asarray(L["agg_J"], float)
        con = t[J[t, 0] > 0]; s0 = max(int(t[0]), int(con[0]) - 6) if len(con) else int(t[0])
        w = np.linalg.norm(np.asarray(L["cube_w"], float)[t], axis=1); mv = t[w > 0.3]                    # object rotating faster than 0.3 rad/s
        e = min(int(t[-1]), int(mv[-1]) + 8) if len(mv) else int(t[-1]); ticks = np.unique(np.linspace(s0, e, 10).round().astype(int))
        cell = Path(j).parents[2].name; D = F.OUT / "2_flip_keyframes" / f"edgeflip{n}_{cell}_{r['task']}_root{r['root']}_d{d}"
        S = F.scene_of_eval(r)
        try:
            N.hide_backdrops(S)
            mid = int(ticks[len(ticks) // 2]); obj = np.asarray(L["cube_p"][mid], float)
            tgt = 0.5 * (obj + np.array([-0.56, 0.0, 0.0])) + np.array([0.0, 0.0, 0.10])          # figs62L "wide": between object and robot base
            S.from_log(L, mid); az = S.best_az(tgt, [45, 55, 65, 75, 85], 30, 1.5, grp="cube")
            ub = None
            for i in ticks:                                                                       # one crop for all frames: union of the kept pixels
                S.from_log(L, int(i)); rgb, Pw, seg, cam = S.shoot(tgt, az, 30, 1.5)
                a = S.mask(seg, Pw, ["robot", "tool", "cube", "fix"])                          # crop on robot, tool, object, fixture (table cut at the frame)
                ys, xs = np.where(a); b = (xs.min(), ys.min(), xs.max(), ys.max())
                ub = b if ub is None else (min(ub[0], b[0]), min(ub[1], b[1]), max(ub[2], b[2]), max(ub[3], b[3]))
            box = (max(ub[0] - 120, 0), max(ub[1] - 120, 0), min(ub[2] + 120, F.W), min(ub[3] + 120, F.H))
            for m, i in enumerate(ticks, 1):
                out = D / f"frame{m:02d}_t{int(i)}.png"
                if out.exists():
                    continue
                S.from_log(L, int(i)); rgb, Pw, seg, cam = S.shoot(tgt, az, 30, 1.5)
                F.save(F.finish(rgb, S.mask(seg, Pw, ["robot", "tool", "cube", "fix", "table"]), box), out, white=True)
                F.prov(dict(image=str(out.relative_to(F.OUT)), source=j, tick=int(i), sim_time_s=round(int(i) * 0.1, 1), decision=d, family=str(L["family"][i]), phase=str(L["phase"][i]),
                            contact_impulse_tool_table_fixture=[round(float(x), 3) for x in L["agg_J"][i]], object=S.sysd["asset"], system=r["system57"]["id"], tool=S.grasp["tool"],
                            grasp=r["system57"]["grasp_id"], episode_success=bool(r.get("success")), note=note, part="T01 table-edge flip key frames (wide, whole uniform table)",
                            flip=n, frame=m, of=len(ticks), camera=cam, camera_fixed_over_frames=True))
                print(out, flush=True)
        finally:
            S.close()


if __name__ == "__main__":
    main()
