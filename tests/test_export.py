import numpy as np

from sensing.run import excerpt, group_interval, predict_radio


def test_excerpts():
    t = np.arange(150) * 1000 / 15
    y = np.r_[np.zeros(50), np.ones(40), np.full(60, 3)]
    idx = excerpt(t, y, 1)
    assert y[idx[0]] == 0 and y[idx[-1]] == 3 and np.max(np.diff(t[idx])) < 100


def test_reference_independence():
    from sklearn.dummy import DummyClassifier

    from sensing.data import Scaling
    from sensing.pose import Net

    rng = np.random.default_rng(0)
    a = rng.random((12, 8, 3), dtype=np.float32)
    model = (Net(4), np.zeros((17, 2)), np.ones((17, 2)))
    clf = DummyClassifier(strategy="prior").fit(a.reshape(12, -1), np.arange(12) % 9)
    metadata = {"x": a, "label": np.arange(12), "j": rng.random((12, 17, 3))}
    inputs = Scaling(a), clf, model
    first = predict_radio(*inputs, metadata["x"])
    del metadata["label"], metadata["j"]
    second = predict_radio(*inputs, metadata["x"])
    assert all(np.array_equal(u, v) for u, v in zip(first, second))


def test_grouping():
    assert group_interval(np.array([1.0, 1.0]), np.array([1, 1]), np.array([0, 1])) == [
        1.0,
        1.0,
    ]
