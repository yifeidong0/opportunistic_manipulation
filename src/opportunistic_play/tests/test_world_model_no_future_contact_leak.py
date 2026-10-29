import inspect

import torch

from opportunistic_play.models import features
from opportunistic_play.models.features import N_SCALAR


def test_features_use_only_current_state_and_action():
    """features() signature takes (state, action, descriptor, edge): no next state, no simulator handle."""
    sig = inspect.signature(features.features)
    assert list(sig.parameters) == ["st", "a", "desc", "obj"]
    src = inspect.getsource(features.features) + inspect.getsource(features.compose)
    assert "get_contacts" not in src and "env." not in src and "measure(" not in src and "s1" not in src


def test_compose_derives_next_tokens_from_prediction_only():
    from opportunistic_play.envs.effectors import EffectorGeometry
    B = 4; g = EffectorGeometry("jaw"); desc = torch.as_tensor(g.descriptor())[None].expand(B, -1, -1)
    st = dict(cp=torch.zeros(B, 3), cR=torch.eye(3).expand(B, 3, 3).clone(), cv=torch.zeros(B, 3), cw=torch.zeros(B, 3), tp=torch.tensor([[0, 0, 0.1]] * B),
              tR=torch.eye(3).expand(B, 3, 3).clone(), tv=torch.zeros(B, 3), tw=torch.zeros(B, 3), gap=torch.full((B, 1), 0.05), tok=torch.zeros(B, 3, 17),
              step=torch.zeros(B, 7), eff=torch.zeros(B, dtype=torch.long))
    y = torch.zeros(B, features.N_OUT); y[:, 19 + 8 * 0 + 2] = 5.0        # robot pair predicted sticking
    from opportunistic_play.objects import BoxObject
    obj = BoxObject([0.057] * 3)
    st2, probs = features.compose(st, torch.zeros(B, 7), y, desc, obj)
    assert st2["tok"].shape == (B, 3, 17) and float(st2["tok"][0, 0, 0]) == 1.0
    scal, pts, _ = features.features(st2, torch.zeros(B, 7), desc, obj)
    assert scal.shape == (B, N_SCALAR)
