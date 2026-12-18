import numpy as np
import pytest

from sensing.infer import infer


def test_released_model():
    with np.load("models/example.npz") as example:
        result = infer(example["x"])
        for key in ("prob", "cnn", "template"):
            np.testing.assert_allclose(result[key], example[key], rtol=1e-5, atol=1e-4)
        assert result["cnn"].shape == (1, 17, 2)
        assert np.isclose(result["prob"].sum(), 1)
    with pytest.raises(ValueError):
        infer(np.full((1, 8, 64), np.nan))
    with pytest.raises(ValueError):
        infer(np.ones((1, 8, 63)))
