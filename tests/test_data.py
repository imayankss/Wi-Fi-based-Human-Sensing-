import numpy as np
import pytest

from sensing.data import Scaling, magnitude, split, stable, windows
from sensing.fetch import verified


def test_checksum(tmp_path):
    p = tmp_path / "x"
    p.write_bytes(b"abc")
    assert verified(
        p,
        {
            "size": 3,
            "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        },
    )
    assert not verified(p, {"size": 3, "sha256": "bad"})


def test_amplitude():
    assert magnitude([3], [4])[0] == 5
    with pytest.raises(ValueError):
        magnitude([1, 2], [1])


def test_causal_edges_and_dropout():
    t = np.r_[np.arange(11000, 12001, 25), 12001]
    a = np.ones((len(t), 2), dtype="f")
    a[[0, -1]] = 100
    a[-6:-2, 0] = [1, 2, 4, 5]
    a[-2, 0] = 3
    x, good = windows(t, a, np.array([12000, 12400]))
    assert list(good) == [True, False]
    assert x[0, 0, 0] == 1 and x[0, -1, 0] == 3 and np.nanmax(x[0]) == 3


def test_stable():
    y = np.r_[np.zeros(11), 1, np.full(11, 3)]
    mask = stable(y, np.arange(len(y)) * 100)
    assert np.flatnonzero(mask).tolist() == [10, 21, 22]
    assert not stable(np.array([0, 0, 0]), np.arange(3) * 500).any()


def test_split():
    assert split({"source_session": "test_data", "devices": []}) == "test"
    assert (
        split({"source_session": "x", "devices": ["REMOTE_148", "REMOTE_6"]})
        == "validation"
    )
    assert split({"source_session": "x", "devices": ["REMOTE_12"]}) == "train"


def test_training_scaling():
    a = np.array([[[1, 0], [3, 0], [np.nan, np.nan]]])
    prep = Scaling(a)
    before = prep(a)
    assert (
        np.isfinite(before).all() and before.shape == (1, 3, 2) and before[0, 2, 1] == 1
    )
    prep(a * 100)
    assert np.array_equal(prep(a), before)
