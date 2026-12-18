"""Masked 2D regression and reference-relative evaluation."""

import numpy as np
import torch
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torch import nn

from .data import BINS, STILL

JOINTS = ["Nose", "Left eye", "Right eye", "Left ear", "Right ear"] + [
    f"{side} {part}"
    for part in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")
    for side in ("Left", "Right")
]


class Net(nn.Module):
    def __init__(self, channels):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Conv1d(channels, 32, 3, padding=1),
            nn.ReLU(),
            nn.Conv1d(32, 64, 3, padding=1),
            nn.ReLU(),
            nn.Flatten(),
            nn.Linear(BINS * 64, 128),
            nn.ReLU(),
            nn.Linear(128, 34),
        )

    def forward(self, x):
        return self.layers(x.transpose(1, 2)).reshape(-1, 17, 2)


def loss(pred, target, valid):
    delta = nn.functional.smooth_l1_loss(pred, target, reduction="none")
    return (delta * valid[:, :, None]).sum() / (2 * valid.sum().clamp(min=1))


def measure(pred, j, y):
    ref = j[:, :, :2]
    ok = j[:, :, 2] >= 0.3
    high = np.where(ok[:, :, None], ref, -np.inf).max(1)
    low = np.where(ok[:, :, None], ref, np.inf).min(1)
    diagonal = np.linalg.norm(high - low, axis=1)
    keep = (ok.sum(1) >= 6) & (diagonal > 0)
    ok &= keep[:, None]
    errors = np.linalg.norm(pred - ref, axis=2)
    hits = errors <= 0.1 * diagonal[:, None]

    def frac(mask):
        return float(hits[mask].mean()) if mask.any() else None

    moving = ~np.isin(y, STILL)
    return {
        "pck": frac(ok),
        "median": float(np.median(errors[ok])) if ok.any() else None,
        "transition": frac(ok & moving[:, None]),
        "stationary": frac(ok & ~moving[:, None]),
        "excluded": int((~keep).sum()),
        "visible": int(ok.sum()),
        "byAction": [frac(ok & (y == c)[:, None]) for c in range(9)],
        "byJoint": [frac(ok & (np.arange(17) == i)) for i in range(17)],
    }


def fit_baselines(x, y, j):
    valid = j[:, :, 2] >= 0.3

    def average(rows):
        return np.stack([j[rows & v, i, :2].mean(0) for i, v in enumerate(valid.T)])

    mean = average(np.ones(len(j), bool))
    templates = np.stack([average(y == c) for c in range(9)])
    ridge = [
        make_pipeline(StandardScaler(), Ridge(alpha=1000)).fit(x[v], j[v, i, :2])
        for i, v in enumerate(valid.T)
    ]
    return mean, templates, ridge


def predict_baselines(base, x, actions):
    mean, templates, ridge = base
    return {
        "Mean pose": np.broadcast_to(mean, (len(x), 17, 2)),
        "Class template": templates[actions],
        "Ridge": np.stack([model.predict(x) for model in ridge], axis=1),
    }


def tensors(x, j, mean, std):
    valid = j[:, :, 2] >= 0.3
    keep = valid.any(1)
    return tuple(
        torch.from_numpy(a[keep]) for a in (x, (j[:, :, :2] - mean) / std, valid)
    )


@torch.no_grad()
def predict(model, x):
    net, mean, std = model
    return (
        torch.cat([net(z) for z in torch.from_numpy(x).split(512)]).numpy() * std + mean
    )


def fit(x, j, vx, vj, seed):
    torch.manual_seed(seed)
    labels = np.where(j[:, :, 2:] >= 0.3, j[:, :, :2], np.nan)
    mean = np.nanmean(labels, axis=0)
    std = np.nanstd(labels, axis=0).clip(min=1)
    train = tensors(x, j, mean, std)
    val = tensors(vx, vj, mean, std)
    if seed == 42:
        probe = Net(x.shape[2])
        opt = torch.optim.AdamW(probe.parameters(), lr=0.003)
        a, b, c = [d[:16] for d in train]
        for iteration in range(100):
            err = loss(probe(a), b, c)
            if iteration == 0:
                initial = err.item()
            opt.zero_grad()
            err.backward()
            opt.step()
        print("Tiny batch", initial, err.item(), flush=True)
        assert err.item() < 0.2 * initial
    net = Net(x.shape[2])
    opt = torch.optim.AdamW(net.parameters(), lr=0.001)
    history = []
    best = float("inf")
    for epoch in range(12):
        net.train()
        for ids in torch.randperm(len(train[0])).split(256):
            a, b, c = [d[ids] for d in train]
            opt.zero_grad()
            loss(net(a), b, c).backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            score = loss(
                torch.cat([net(z) for z in val[0].split(512)]), *val[1:]
            ).item()
        print(seed, epoch, score, flush=True)
        history.append(score)
        if score < best:
            best = score
            checkpoint = {k: v.clone() for k, v in net.state_dict().items()}
            best_epoch = epoch
        elif epoch - best_epoch >= 3:
            break
    net.load_state_dict(checkpoint)
    return (net, mean, std), history
