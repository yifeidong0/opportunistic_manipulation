import numpy as np
from scipy.spatial.transform import Rotation as R

from opportunistic_play.contacts.archive import ContactArchive
from opportunistic_play.contacts.extract import MODE_IDX, patch_center_normal, patch_index


def test_patch_roundtrip():
    for i in range(54):
        c, n = patch_center_normal(i, 0.057)
        assert patch_index(c, 0.057) == i
        assert abs(np.linalg.norm(n) - 1) < 1e-9 and abs(c @ n - 0.0285) < 1e-9


def test_novelty_counts_events_not_frames():
    a = ContactArchive(0.057)
    agg = dict(active=np.array([True, True, False]), x_c=np.array([[0.0285, 0, 0], [0, 0, -0.0285], [np.nan] * 3]), J=np.array([5.0, 1.0, 0.0]))
    modes = np.array([MODE_IDX["sticking"], MODE_IDX["sticking"], MODE_IDX["none"]])
    b1, ev1 = a.update_contacts(agg, modes, None)
    b2, ev2 = a.update_contacts(agg, modes, modes)        # sustained frame
    assert b1 > 0 and len(ev1) == 2 and b2 == 0 and ev2 == []


def test_free_space_gets_no_dynamics_reward():
    a = ContactArchive(0.057)
    R0 = R.identity(); R1 = R.from_euler("z", 40, degrees=True)
    assert a.update_dynamics(R0, np.zeros(3), R1, np.zeros(3), robot_contact=False) == 0.0
    assert a.update_dynamics(R0, np.zeros(3), R1, np.zeros(3), robot_contact=True) > 0.0


def test_semantic_only_transfer_drops_source_actions():
    a = ContactArchive(0.057); a.add_snippet(np.zeros((6, 7)), "approach", 1.0, np.random.default_rng(0)); a.patch_pair[(3, "robot")] = 4
    b = ContactArchive.from_dict(a.to_dict(), semantic_only=True)
    assert b.snippets == [] and b.patch_pair[(3, "robot")] == 4
