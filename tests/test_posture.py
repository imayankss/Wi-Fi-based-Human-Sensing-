import numpy as np

from sensing.posture import controls, features, scores


def test_features():
    x = np.array([[[1.0, 2], [2, 4], [3, 6]]])
    assert np.allclose(
        features(x), [[2, 4, np.std([1, 2, 3]), np.std([2, 4, 6]), 1, 2]]
    )


def test_control():
    group = np.repeat([3, 8], 12)
    y = np.tile([0, 1, 2], 8)
    other, same = controls(y, group)
    for index in (other, same):
        assert (group[index] == group).all()
        assert (index != np.arange(len(group))).all()
    assert (y[other] != y).all() and (y[same] == y).all()


def test_metrics():
    s = scores(np.array([0, 3, 6]), np.array([0, 0, 0]), [0, 3, 6])
    assert s["accuracy"] == 1 / 3 and s["f1"] == 1 / 6
