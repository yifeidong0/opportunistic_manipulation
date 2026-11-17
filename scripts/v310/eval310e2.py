"""Phase 3.10 table-edge evaluation, v2 (RESULTS §17; copy of eval310e.py, which stays frozen for its running arm, with two changes: the
edge-flip primitive v2 (edge310b.EdgeFlip310b) and a SUPPORT-FACE criterion: a flip about the edge axis turns the face now facing +y
(inward) into the bottom and the top face to +y, so the option predicts the angle between the goal's down-facing body axis and -z after the
flip and executes it when that face error drops by >= face_gain (default 45 deg); yaw is left to the MPC afterwards; consecutive flips are
allowed, so upside-down goals take two flips). Original v1 description:
 scripts/v310/eval310.py's control loop in the finite-table scene (edge310), applied as
exact, asserted source replacements at import (eval310.py itself is unchanged). Every arm run with this file sees the same scene and the
same relocated trials:
  * relocation: before the environment is built, start, goal position and fixture are shifted along y so that the object's COM starts
    m_t inside the edge (m_t in [0.04, 0.10] m from sha256(trial id)); a goal closer than 6 cm to the edge is clamped (recorded); a trial
    whose fixture would extend past the edge is excluded (recorded as invalid, edge_excluded);
  * edge-flip route option (controller key "eflip"; absent = the plain controller in the edge scene): at each route decision, if the COM is
    within max_margin of the edge, the outcome of an edge flip is predicted by an ANALYTIC model (rotation by phi about the edge-parallel
    axis, -x; no learning) and the primitive (edge310.EdgeFlip310) is executed when its predicted rotation error beats the MPC's predicted
    error by margin and the current error by min_gain; it runs up to 400 ticks (other routes keep the 80-tick chunk).
Also registers FRESHFACE310.  python scripts/v310/eval310e.py --ctrl edge_anchor310 --seed 0 --out results/phase_3_10/eval/edge_dev/<ctrl> --ids ..."""
import json, sys, types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from opportunistic_play.phase310 import edge310
edge310.install_edge_scene()

HELPERS = '''
import hashlib as _hl
from opportunistic_play.phase310 import edge310 as _EDGE


def _EDGE_MARGIN(tid):
    return 0.04 + 0.06 * (int(_hl.sha256((tid + ":310edge").encode()).hexdigest()[:8], 16) / 0xFFFFFFFF)


def _edge_relocate(t):
    """Shift start, goal position and fixture along y so that the COM starts _EDGE_MARGIN(id) inside the edge (analytic, before the env)."""
    from opportunistic_play.objects import ObjectModel
    split = json.loads(E38.TB.read_text()); spec_ = DR.sim_spec(object_spec(split, t["asset"]), t.get("phys")) if t.get("phys") else object_spec(split, t["asset"])
    com_b = np.asarray(ObjectModel.from_spec(spec_).hull.center_mass, float); q0 = R.from_quat(t["q_start_xyzw"]); c_y = float(t["origin_xy"][1]) + float(q0.apply(com_b)[1])
    mt = _EDGE_MARGIN(t["id"]); dy = (_EDGE.EDGE_Y + mt) - c_y; info = dict(edge_y=_EDGE.EDGE_Y, dy=dy, com_margin_target=mt)
    t = dict(t, origin_xy=[float(t["origin_xy"][0]), float(t["origin_xy"][1]) + dy])
    if t.get("p_goal_xy") is not None:
        g = [float(t["p_goal_xy"][0]), float(t["p_goal_xy"][1]) + dy]
        if g[1] < _EDGE.EDGE_Y + 0.06:
            # goal too close to / past the edge: reflect the goal's y-displacement from the start inward (fixed rule), clamp if still too close
            gy = float(t["origin_xy"][1]) + abs(g[1] - float(t["origin_xy"][1])); info["goal_reflected"] = True
            if gy < _EDGE.EDGE_Y + 0.06:
                info["goal_clamped_m"] = _EDGE.EDGE_Y + 0.06 - gy; gy = _EDGE.EDGE_Y + 0.06
            g[1] = gy
        t["p_goal_xy"] = g
    if t.get("boxes"):
        bx = [dict(b, center=[float(b["center"][0]), float(b["center"][1]) + dy, float(b["center"][2])]) for b in t["boxes"]]
        if any(b["center"][1] - max(b["half"][0], b["half"][1]) < _EDGE.EDGE_Y + 0.005 for b in bx):
            info["excluded"] = "fixture_past_edge"
        t["boxes"] = bx
    t["edge"] = info; return t


def _face_err(Rc, R_goal):
    """Angle (deg) between the goal's down-facing body axis, seen in the world at orientation Rc, and -z (support-face error, yaw-free)."""
    d_b = R_goal.inv().apply([0.0, 0.0, -1.0]); n = Rc.apply(d_b); return float(np.degrees(np.arccos(np.clip(-n[2], -1.0, 1.0))))


def _eflip_option(spec, m, R_goal, e36, g, obj, u):
    ef = spec.get("eflip")
    if not ef or R_goal is None:
        return None, None
    Rc = wxyz_to_R(m["q"]); oh, cm, ext = _EDGE.overhang(obj, Rc, m["p"])
    if cm > float(ef.get("max_margin", 0.12)) or cm < 0.015:
        return None, None
    f_now = _face_err(Rc, R_goal); Rf = R.from_rotvec(np.array([-1.0, 0.0, 0.0]) * np.radians(90.0)) * Rc; f_flip = _face_err(Rf, R_goal)
    info = dict(face_now=round(f_now, 1), face_flip=round(f_flip, 1), com_margin=round(cm, 3), e_now=round(float(geodesic_deg(Rc, R_goal)), 1))
    if not (f_flip <= f_now - float(ef.get("face_gain", 45.0))):
        return None, info
    if ef.get("version", "v2") == "v3":
        from opportunistic_play.phase310.edge310c import EdgeFlip310c as _EF
    else:
        from opportunistic_play.phase310.edge310b import EdgeFlip310b as _EF
    prim = _EF(dict(Phi=float(np.radians(100.0))), g, obj, [], u); ok, why = prim.prepare(m); info["prep"] = why
    return (prim if ok else None), info


def run_hyb310(t, spec, wm36, wm38, l2, feat, max_actions, seed, out_f, prov):
    t = _edge_relocate(t)
    if t["edge"].get("excluded"):
        atomic_json(dict(id=t["id"], ctrl=spec["name"], seed=seed, edge=t["edge"], invalid_start=True, init_status="edge_excluded", success=False, success_task=False, reason="edge_excluded", n_actions=0, finished=time.strftime("%Y-%m-%d %H:%M:%S"), exit="edge_excluded"), out_f); return
    return _run_hyb310_inner(t, spec, wm36, wm38, l2, feat, max_actions, seed, out_f, prov)
'''
REPL = [
    ("def run_hyb310(t, spec, wm36, wm38, l2, feat, max_actions, seed, out_f, prov):\n", "def _run_hyb310_inner(t, spec, wm36, wm38, l2, feat, max_actions, seed, out_f, prov):\n"),
    ('hybrid=hc, phys=t.get("phys"), geometry=dict(collision=object_collision_mode(), table_half_m=1.0', 'hybrid=hc, phys=t.get("phys"), edge=t.get("edge"), geometry=dict(collision=object_collision_mode(), table_edge_y=_EDGE.EDGE_Y, table_half_m=1.0'),
    ('''                rr["use38"] = use38; hyb.append(rr);''', '''                if not use38 and spec.get("eflip"):
                    prim_e, info_e = _eflip_option(spec, m, R_goal, e36, g, obj, u)
                    if info_e is not None:
                        rr["eflip"] = info_e
                    if prim_e is not None:
                        prim = prim_e; use38 = True; rr["choice"] = "eflip"
                rr["use38"] = use38; hyb.append(rr);'''),
    ('n_act - k0 < int(hc["chunk"])', 'n_act - k0 < (400 if prim.u.get("family") == "eflip" else int(hc["chunk"]))'),
    ('print(f"[eval310 {spec[\'name\']}]', 'print(f"[eval310e2 {spec[\'name\']}]'),
    ('\n\ndef load_l2(spec):', HELPERS + '\n\ndef load_l2(spec):'),
]
src = (ROOT / "scripts/v310/eval310.py").read_text()
for a, b in REPL:
    assert src.count(a) == 1, f"eval310e: replacement anchor not found exactly once: {a[:70]!r}"
    src = src.replace(a, b)
E = types.ModuleType("eval310e2"); E.__file__ = str(ROOT / "scripts/v310/eval310.py"); sys.modules["eval310e2"] = E
exec(compile(src, str(ROOT / "scripts/v310/eval310.py") + " [+ eval310e2 edge scene / eflip v2 face rule]", "exec"), E.__dict__)
for _n in ("MANIFEST_310_freshface.json", "MANIFEST_310_edgedev.json", "MANIFEST_310_edgefresh.json"):
    _f = E.D / _n
    if _f.exists():
        _m = json.loads(_f.read_text())
        for t in _m["trials"]:
            E.E38.TRIALS[t["id"]] = t
        E.MSHA[_n] = _m.get("sha256")

if __name__ == "__main__":
    E.main()
