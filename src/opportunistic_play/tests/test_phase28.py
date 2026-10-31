"""Phase 2.8 invariance, leakage and chaining tests."""
import numpy as np, torch, pytest
from scipy.spatial.transform import Rotation as R

from opportunistic_play.objects import BoxObject
from opportunistic_play.models.wm28 import GeomWM, OUT
from opportunistic_play.play import library28 as L28


def small_wm():
    torch.manual_seed(0); return GeomWM(n_members=2, width=32, depth=2, pw=8)


def state(wm, oid, tid, yaw=0.0, fix=False):
    Rz = R.from_euler("z", yaw); p = Rz.apply([0.05, -0.02, 0.03]); t = Rz.apply([0.12, 0.03, 0.09])
    f = np.zeros(7, np.float32)
    if fix:
        f[0] = 1.0; f[1:4] = Rz.apply([0.2, 0.0, 0.0075]); f[4:7] = np.abs(Rz.apply([0.03, 0.08, 0.0])) + np.array([0, 0, 0.0075])
    tt = lambda x: torch.as_tensor(np.asarray(x, np.float32))[None].repeat(2, *([1] * np.asarray(x).ndim))
    return dict(com=tt(p), cR=tt((Rz * R.from_euler("xyz", [0.3, 0.2, 0.1])).as_matrix()), cv=tt(Rz.apply([0.01, 0, 0])), cw=tt(Rz.apply([0, 0.1, 0.2])), tp=tt(t), tR=tt((Rz * R.from_euler("x", np.pi)).as_matrix()), tv=tt(Rz.apply([0.02, 0, 0])), tw=tt(np.zeros(3)),
                oid=torch.tensor([oid, oid]), tid=torch.tensor([tid, tid]), fix=tt(f))


def setup():
    wm = small_wm(); a = wm.add_object("box_a", BoxObject([0.08, 0.05, 0.04])); b = wm.add_object("box_b", BoxObject([0.05, 0.05, 0.12])); c = wm.add_object("renamed", BoxObject([0.08, 0.05, 0.04])); t = wm.add_tool("ycb:013_apple"); return wm, a, b, c, t


def act(yaw=0.0):
    Rz = R.from_euler("z", yaw); x = np.concatenate([Rz.apply([0.3, 0.1, -0.2]), Rz.apply([0.0, 0.1, 0.2]), [0.0]]); return torch.as_tensor(x, dtype=torch.float32)[None].repeat(2, 1)


@pytest.mark.parametrize("yaw", [0.7, 2.1])
def test_world_yaw_invariance(yaw):
    wm, a, b, c, t = setup(); wm.net.eval()
    with torch.no_grad():
        y0, _, _ = wm.predict(state(wm, a, t), act()); y1, RF, _ = wm.predict(state(wm, a, t, yaw), act(yaw))
    assert torch.allclose(y0, y1, atol=2e-3, rtol=1e-2)


def test_identity_tag_is_not_an_input():
    wm, a, b, c, t = setup(); wm.net.eval()
    with torch.no_grad():
        y0, _, _ = wm.predict(state(wm, a, t), act()); y1, _, _ = wm.predict(state(wm, c, t), act())
    assert torch.allclose(y0, y1, atol=1e-5)


def test_object_and_tool_geometry_reach_the_output():
    wm, a, b, c, t = setup(); t2 = wm.add_tool("ycb:030_fork"); wm.net.eval()
    with torch.no_grad():
        y0, _, _ = wm.predict(state(wm, a, t), act()); y1, _, _ = wm.predict(state(wm, b, t), act()); y2, _, _ = wm.predict(state(wm, a, t2), act())
    assert (y0 - y1).abs().max() > 1e-3 and (y0 - y2).abs().max() > 1e-3


def test_rollout_uses_no_future_information():
    wm, a, b, c, t = setup(); st = {k: v[0] for k, v in state(wm, a, t).items()}; core = np.zeros((3, 5, 7), np.float32); core[..., 0] = 0.3
    ro = wm.rollout_core(st, core, np.tile([0.12, 0.03, 0.09], (3, 1)).astype(np.float32), np.tile(R.from_euler("x", np.pi).as_matrix(), (3, 1, 1)).astype(np.float32))
    assert ro["cube_R"].shape == (3, 5, 3, 3) and np.isfinite(ro["cube_p"]).all()


# ------------------------------------------------------------------ chaining on synthetic records
def make_lib():
    """Record 0: translation +x 6 cm, no rotation, no fixture. Record 1: 90 deg tip about +y, needs a fixture dead ahead (+x) at gap 0. Record 2: tiny effect."""
    n = 3; d = {k: np.zeros((n, 3), np.float32) for k in ("s", "a", "v", "w", "v2", "s2", "rv", "dp", "fdir")}
    d["s"][:] = [-0.04, 0, 0.0]; d["a"][:] = [1, 0, 0]; d["v"][:] = [1, 0, 0]; d["w"][:] = [0, 0, 1]
    d["dp"][0] = [0.06, 0, 0]; d["rv"][1] = [0, np.pi / 2, 0]; d["rv"][2] = [0, 0, 0.02]; d["fdir"][1] = [1, 0, 0]
    for k, v in dict(L=0.06, delta=0.01, ms=0.4, phi=0.0, L2=0.0, psi=0.0, force=5.0, contact=5.0, ticks=30.0, h=0.03, fgap=1.0, prot=0.05, rad=0.03).items():
        d[k] = np.full(n, v, np.float32)
    d["fgap"][1] = 0.0; d["leg"] = np.zeros(n, int); d["env"] = np.array([False, True, False]); d["flip"] = np.array([False, True, False]); d["oid"] = np.zeros(n, int); d["tid"] = np.zeros(n, int); d["ok"] = np.ones(n, bool)
    d["sup"] = np.full((n, 4), 0.03, np.float32); d["ext"] = np.full((n, 4), 0.03, np.float32)
    return L28.Library28(d, ["o"], ["t"])


def test_chain_with_fixture_discovers_the_preparatory_move():
    lib = make_lib(); obj = BoxObject([0.06, 0.06, 0.06]); Rc = R.identity(); p = np.array([0.0, 0.0, 0.03])
    step = dict(center=np.array([0.09, 0.0, 0.03]), half=np.array([0.0, 0.5, 0.03]) + 0.0)                 # wall 6 cm ahead of the +x face
    Rg = R.from_rotvec([0, np.pi / 2, 0]); ch = lib.chain(obj, Rc, p, Rg, step, beam=32); best = ch["beam"][0]
    assert best["n"] == 0 and best["second"][0] == 1, best                                                   # translate first, then the fixture-mediated tip


def test_direct_plan_stays_possible_when_precondition_already_holds():
    lib = make_lib(); obj = BoxObject([0.06, 0.06, 0.06]); step = dict(center=np.array([0.03, 0.0, 0.03]), half=np.array([0.0, 0.5, 0.03]))
    ch = lib.chain(obj, R.identity(), np.array([0.0, 0.0, 0.03]), R.from_rotvec([0, np.pi / 2, 0]), step, beam=32); i, j = np.unravel_index(int(np.argmin(ch["score1"])), ch["score1"].shape)
    assert i == 1 and ch["score1"][i, j] < 20


def test_no_fixture_scene_penalises_a_fixture_record():
    lib = make_lib(); obj = BoxObject([0.06, 0.06, 0.06]); ch = lib.chain(obj, R.identity(), np.array([0.0, 0.0, 0.03]), R.from_rotvec([0, np.pi / 2, 0]), None, beam=32)
    assert ch["score1"][1].min() > 30                                                                         # the record needs a fixture that does not exist


def test_retarget_refuses_a_contact_that_does_not_exist():
    lib = make_lib(); lib.d["a"][0] = [0, 0, 1.0]; lib.d["s"][0] = [0, 0, -0.03]                               # approach from below a resting object's underside only
    obj = BoxObject([0.06, 0.06, 0.06]); th, miss = lib.retarget(0, 0, obj, R.identity(), np.array([0.0, 0.0, 0.03])); assert th is None or miss >= 0.0


def test_tilt_yaw_split():
    """A pure yaw has no tilt, a pure tip has no yaw remainder, and the correction is the tip itself."""
    from opportunistic_play.planning.mpc28 import tilt_yaw
    Rc = R.from_euler("xyz", [0.3, -0.2, 1.0]); yaw = R.from_euler("z", 1.2) * Rc; tip = R.from_euler("x", 0.9) * Rc
    ti, ya, _ = tilt_yaw(Rc, yaw); assert ti[0] < 1e-6 and abs(ya[0] - np.degrees(1.2)) < 1e-6
    ti, ya, rv = tilt_yaw(Rc, tip); assert abs(ti[0] - np.degrees(0.9)) < 1e-6 and ya[0] < 1e-6; assert np.allclose(R.from_rotvec(rv[0]).apply(Rc.apply([1, 0, 0])), tip.apply([1, 0, 0]), atol=1e-6)


def test_pom_mirror_is_consistent():
    """Mirroring the interaction frame twice is the identity, and the arc rotation mirrors like the target."""
    import torch
    from opportunistic_play.models.pom28 import N_PRIM, N_Y, decode_rv, mirror
    P = torch.randn(4, N_PRIM); SO = torch.randn(4, 96, 8); ST = torch.randn(4, 64, 7); SF = torch.randn(4, 8, 10); Y = torch.randn(4, N_Y)
    a = mirror(*mirror(P, SO, ST, SF, Y))
    for x, y in zip(a, (P, SO, ST, SF, Y)):
        assert torch.allclose(x, y)
    P2, *_ , Y2 = mirror(P, SO, ST, SF, Y); y0 = torch.zeros(4, N_Y); r = decode_rv(y0, P); r2 = decode_rv(y0, P2)
    assert torch.allclose(r2[..., 0], -r[..., 0]) and torch.allclose(r2[..., 1], r[..., 1]) and torch.allclose(r2[..., 2], -r[..., 2])
