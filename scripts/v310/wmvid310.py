"""Phase 3.10 world-model-versus-simulator video: scripts/v38/wmvid38.py unchanged (same start state and same executed primitive shown as
the simulator's recorded rollout | the tick model L1 driving the executor on its own predictions | the macro model's settled-pose keyframe,
with measured / predicted rotations, errors and durations in the sidebar; 1.0x; 0.4 s white between episodes; grasp catalog CATALOG_39 and
predicted-member wireframes from the scan outline for mesh objects), pointed at the
corrected-geometry play P310 (held-out roots only, sha256(ctx|root) % 5 == 0) and able to load Phase 3.10 macro models
(results/phase_3_10/models/l2_<tag>, falling back to results/phase_3_8/models).
  OPLAY_OBJ_COLLISION=decomp OPLAY_SPLIT=docs/cross_object_2_8b/SPLIT_V3.json PYTHONPATH=src python scripts/v310/wmvid310.py --root results/phase_3_10/play/P310 --wm results/phase_3_8/models/l1_38b --l2 310_rank_s0 --n 40 --out results/phase_3_10/videos/wm310/wm310.mp4"""
import os, sys
from pathlib import Path

os.environ.setdefault("OPLAY_CATALOG", "docs/cross_effector_wm_3_9/CATALOG_39.json"); sys.path.insert(0, "src"); sys.path.insert(0, "scripts/v38")
import types as _types

_ROOT = Path(__file__).resolve().parents[2]


def _patched(path, name, repl, package=None):
    """Module built from path's source with exact, asserted replacements (the shared file itself is not edited)."""
    src = Path(path).read_text()
    for a, b in repl:
        assert src.count(a) == 1, f"{name}: anchor not found exactly once: {a[:70]!r}"
        src = src.replace(a, b)
    mod = _types.ModuleType(name); mod.__file__ = str(path)
    if package:
        mod.__package__ = package
    sys.modules[name] = mod; exec(compile(src, f"{path} [+ {name} patches]", "exec"), mod.__dict__); return mod


# Arm-consistency fix (2026-11-17, user report: in the prediction panels only the tool moved while the arm stayed at its start / reset pose).
# The rigid grasp fixes the tool to the gripper (T_WT = T_WG T_GT), so the prediction panels now draw the arm by IK at the PREDICTED gripper
# pose: (1) imagine38's trace also records the predicted gripper rotation tR (before, the L1 tool pose combined the predicted gripper position
# with the start rotation); (2) the L2 keyframe gets its predicted gripper pose from L2's TCP outputs (mu[12:15] displacement, mu[15:18]
# rotation, as planning/mpc38._compose_m) and shows the tool; (3) render_pred sets the arm joints by IK seeded per panel from the previous
# frame; frames without an IK solution keep the last solution and are counted (manifest ik_fail). The simulator panel was already correct.
_IM = _patched(_ROOT / "src/opportunistic_play/phase38/imagine38.py", "imagine38_v310", [
    ('tp=s["tp"].cpu().numpy().copy(), pc=pc.copy(),', 'tp=s["tp"].cpu().numpy().copy(), tR=s["tR"].cpu().numpy().copy(), pc=pc.copy(),')], package="opportunistic_play.phase38")
W = _patched(_ROOT / "scripts/v38/wmvid38.py", "wmvid38", [
    ('ep=int(np.argmax(P["ep"][k, 0]))))', 'ep=int(np.argmax(P["ep"][k, 0])), tcp=np.asarray(m0["tcp_p"], float) + Rc.apply(mu[12:15]), tR=(wxyz_to_R(m0["tcp_q"]) * R.from_rotvec(mu[15:18])).as_matrix()))'),
    ('T_WG[:3, :3] = Rt; T_WG[:3, 3] = tp;', 'T_WG[:3, :3] = so3.mean_rotation(torch.as_tensor(tr["tR"]), 0).numpy() if "tR" in tr else Rt; T_WG[:3, 3] = tp;'),
    ('im_l2 = E.render_pred(l2_mean, l2_mem, None, E.gh2)', 'Tg2 = np.eye(4); Tg2[:3, :3] = so3.mean_rotation(torch.as_tensor(np.stack([e["tR"] for e in E.l2_pred])), 0).numpy(); Tg2[:3, 3] = np.mean([e["tcp"] for e in E.l2_pred], 0); Tt2 = Tg2 @ T_GT; im_l2 = E.render_pred(l2_mean, l2_mem, (Tt2[:3, 3], R_to_wxyz(R.from_matrix(Tt2[:3, :3]))), E.gh2)'),
    ('u = self.u; u.agent.robot.set_qpos(self.q_rest);', 'u = self.u; u.agent.robot.set_qpos(_arm_qpos(self, tool_pq, ghost is self.gh2));'),
    ('L1-38 closed-loop imagination (mean solid, members = blue wireframes; arm not predicted)', 'L1 imagination (mean solid, members blue; arm: IK to predicted gripper)'),
    ('"L2-38 endpoint KEYFRAME (interval unmodelled; members = orange wireframes)"', '"L2 endpoint KEYFRAME (interval unmodelled; members orange; arm: IK)"'),
    ('manifest.append(dict(ctx=d.name,', 'manifest.append(dict(ik_fail=getattr(E, "ik_fail", 0), arm="ik_to_predicted_gripper", ctx=d.name,'),
    ('\ndef main():', """
def _arm_qpos(E, tool_pq, key):
    \"\"\"Arm joints holding the tool at tool_pq with the recorded grasp: T_WG = T_WT T_GT^-1, IK seeded from this panel's previous frame (or the
    recorded start joints); the recorded start joints when there is no tool pose; the last solution (counted in E.ik_fail) if IK has none.\"\"\"
    q_start = np.asarray(E.L["qpos"][0], np.float32)
    if tool_pq is None:
        return torch.as_tensor(q_start)[None]
    T_GT = np.asarray(E.L["T_GT"][0], float).reshape(4, 4); T_WT = np.eye(4); T_WT[:3, :3] = wxyz_to_R(np.asarray(tool_pq[1], float)).as_matrix(); T_WT[:3, 3] = np.asarray(tool_pq[0], float)
    prevs = E.__dict__.setdefault("q_prev", {}); prev = prevs.get(key)
    q, ok = E.u.ik_arm(T_WT @ np.linalg.inv(T_GT), q_init=(prev if prev is not None else q_start[:7]))
    if not ok:
        E.ik_fail = getattr(E, "ik_fail", 0) + 1; q = prev if prev is not None else q_start[:7]
    prevs[key] = np.asarray(q, float)
    return torch.as_tensor(np.concatenate([np.asarray(q, np.float32), q_start[7:]]))[None]


def main():"""),
])
W.imagine = _IM.imagine

_load = W.Macro38.load


def _load310(path, feat=None, dev="cpu"):
    p = Path(path)
    if not p.exists() and (Path("results/phase_3_10/models") / p.name).exists():
        p = Path("results/phase_3_10/models") / p.name
    return _load(p, feat, dev)


W.Macro38.load = staticmethod(_load310)
# the P310 contexts were collected with the Phase 3.9 grasp catalog (index.json catalog_sha), not wmvid38's CATALOG_35
import json as _json
W.CAT = _json.load(open("docs/cross_effector_wm_3_9/CATALOG_39.json"))
_ghosts_init = W.Ghosts.__init__


def _ghosts310(self, u, n, color):
    """Predicted-member wireframes from the scan's feature edges for mesh objects (objdecomp.outline_edges, as the Phase 3.9 goal ghosts), so
    concave objects are drawn with their real outline; boxes keep wmvid38's hull edges."""
    import numpy as np
    import sapien
    from scipy.spatial.transform import Rotation as R
    o = u.obj
    if getattr(o, "kind", None) != "mesh":
        return _ghosts_init(self, u, n, color)
    from opportunistic_play.objdecomp import outline_edges
    sc = getattr(o, "scale", 1.0); Vh, E = outline_edges(o.asset, sc if np.ndim(sc) == 0 else list(sc), max_edges=160); self.acts = []
    mtl = sapien.render.RenderMaterial(base_color=[*color, 1.0], emission=[c * 0.5 for c in color] + [1.0])
    for i in range(n):
        b = u.scene.create_actor_builder()
        for a_i, b_i in E:
            a_, b_ = Vh[a_i], Vh[b_i]; d = b_ - a_; L = float(np.linalg.norm(d))
            if L < 1e-4:
                continue
            rot = R.align_vectors([d / L], [[1.0, 0.0, 0.0]])[0].as_quat(); b.add_capsule_visual(sapien.Pose(p=((a_ + b_) / 2).tolist(), q=[float(rot[3]), float(rot[0]), float(rot[1]), float(rot[2])]), radius=0.0009, half_length=L / 2, material=mtl)
        b.initial_pose = sapien.Pose(p=[2.0 + 0.1 * i, 2.0, -1.0]); self.acts.append(b.build_kinematic(name=f"mem_{i}_{len(u.scene.actors)}"))


W.Ghosts.__init__ = _ghosts310

# OPLAY_WM_ROOTS=rest: the segments whose root is NOT in wmvid38's validation subset (sha256(ctx|scene:root) % 5 != 0), for a second, disjoint
# part. No P310 context was used to train L1 or L2 (both were trained on Phase 3.8 play), so these are unseen too; the sidebar says so instead of
# "held-out root". OPLAY_WM_UNIQUE=0 drops wmvid38's one-segment-per-(context, family) rule for large pools (face changes first, then the
# others in shuffled order), so the part reaches the requested number of segments.
if os.environ.get("OPLAY_WM_ROOTS") == "rest":
    import hashlib
    import numpy as np

    def _pick_rest(root, n, seed=0):
        out = []; rng = np.random.default_rng(seed)
        for d in sorted(Path(root).iterdir()):
            if not (d / "index.json").exists():
                continue
            I = _json.loads((d / "index.json").read_text())
            for si in range(len(I["scenes"])):
                rf = d / f"rec_{si:05d}.json"; nf = d / f"sc_{si:05d}.npz"
                if not rf.exists() or not nf.exists():
                    continue
                for r in _json.loads(rf.read_text()):
                    if r.get("traj") is None or r["endpoint"] == "entry_fail" or r["family"] not in ("tpivot", "hpivot", "seat", "poke", "slide"):
                        continue
                    if int(hashlib.sha256(f"{d.name}|{si}:{r.get('root')}".encode()).hexdigest()[:8], 16) % 5 == 0:
                        continue
                    out.append((d, si, r))
        face = [x for x in out if x[2].get("face_change")]; rest = [x for x in out if not x[2].get("face_change")]; rng.shuffle(face); rng.shuffle(rest)
        sel = []; seen = set()
        for pool in (face, rest):
            for x in pool:
                if len(sel) >= n:
                    break
                k = (x[0].name, x[2]["family"])
                if k in seen and len(pool) > n and os.environ.get("OPLAY_WM_UNIQUE", "1") == "1":
                    continue
                seen.add(k); sel.append(x)
        return sel[:n]

    W.pick_rows = _pick_rest
    from PIL import ImageDraw as _ID
    _text = _ID.ImageDraw.text

    def _text_rest(self, xy, text, *a, **k):
        if isinstance(text, str):
            text = text.replace("held-out root", "unseen play root")
        return _text(self, xy, text, *a, **k)

    _ID.ImageDraw.text = _text_rest

if __name__ == "__main__":
    from opportunistic_play.envs.cube_scene import object_collision_mode
    assert object_collision_mode() == "decomp"
    W.main()
