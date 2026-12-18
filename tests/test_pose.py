import numpy as np
import torch

from sensing.pose import Net, loss, measure


def test_shape_and_mask():
    net = Net(53)
    assert net(torch.zeros(16, 8, 53)).shape == (16, 17, 2)
    p = torch.zeros(1, 17, 2)
    p[:, 3] = 100
    mask = torch.ones(1, 17, dtype=torch.bool)
    mask[:, 3] = False
    assert loss(p, torch.zeros_like(p), mask) == 0


def test_pck():
    j = np.ones((4, 17, 3))
    j[:, 0, 0] = 101
    j[1, 5:, 2] = 0
    j[2, :, 0] = 1
    p = j[:, :, :2].copy()
    p[0, 0, 0] += 11
    p[3, 1, 1] += 10
    s = measure(p, j, np.array([0, 1, 3, 4]))
    assert s["excluded"] == 2 and s["pck"] == 33 / 34 and s["transition"] == 1.0
    assert (
        s["byAction"][0] == 16 / 17
        and s["byAction"][1] is None
        and s["byAction"][4] == 1
    )
