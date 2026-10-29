from opportunistic_play.models.dataset import split_episodes


def test_split_by_episode_is_deterministic():
    eps = [dict(meta=dict(episode_id=f"ds/ep_{i:04d}")) for i in range(50)]
    a = split_episodes(eps, 0.2, 0); b = split_episodes(eps, 0.2, 0)
    assert [e["meta"]["episode_id"] for e in a[1]] == [e["meta"]["episode_id"] for e in b[1]]
    assert 0 < len(a[1]) < 50
