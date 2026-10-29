import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.common import FACE_AXES, face_up_front, geodesic_deg, goal_rotation


def test_six_distinct_colours_and_opposites():
    cols = list(FACE_AXES.values())
    assert sorted(cols) == sorted(["white", "yellow", "red", "orange", "blue", "green"])
    opp = {"white": "yellow", "red": "orange", "blue": "green"}
    for a, b in opp.items():
        ax_a = [k for k, v in FACE_AXES.items() if v == a][0]; ax_b = [k for k, v in FACE_AXES.items() if v == b][0]
        assert ax_a[1] == ax_b[1] and ax_a[0] != ax_b[0]


def test_goal_rotation_roundtrip():
    for top, front in (("white", "green"), ("red", "white"), ("blue", "red"), ("yellow", "orange")):
        Rg = goal_rotation(top, front); ff = face_up_front(Rg)
        assert ff["top"][0] == top and ff["front"][0] == front


def test_orientation_metric_not_quotiented():
    """A 90 deg yaw of a white-up cube is 90 deg away, although the same colour still faces up."""
    R0 = R.identity(); R1 = R.from_euler("z", 90, degrees=True)
    assert abs(geodesic_deg(R0, R1) - 90.0) < 1e-6
    assert face_up_front(R1)["top"][0] == "white"
