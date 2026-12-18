"""Run the released radio-only models without training or camera targets."""

import argparse
from pathlib import Path

import numpy as np
import torch
from scipy.special import softmax

from .data import BINS, LABELS, Scaling
from .pose import Net, predict
from .posture import features

WEIGHTS = Path("models/waveform.npz")


def release(models, templates, example):
    from .run import predict_radio

    prep, clf, (network, mean, std) = models
    scaler, logit = clf.steps[0][1], clf.steps[1][1]
    assert np.array_equal(logit.classes_, np.arange(9))
    weights = {f"net_{k}": v.detach().numpy() for k, v in network.state_dict().items()}
    WEIGHTS.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        WEIGHTS,
        version=1,
        bins=BINS,
        labels=LABELS,
        templates=templates,
        mean=mean,
        std=std,
        offset=scaler.mean_,
        scale=scaler.scale_,
        coef=logit.coef_,
        bias=logit.intercept_,
        **{"prep_" + k: v for k, v in vars(prep).items()},
        **weights,
    )
    _, prob, cnn = predict_radio(*models, example)
    np.savez_compressed(
        WEIGHTS.with_name("example.npz"),
        x=example,
        prob=prob,
        cnn=cnn,
        template=templates[prob.argmax(1)],
    )


def infer(raw):
    x = np.asarray(raw, dtype=np.float32)
    if x.ndim != 3 or x.shape[1:] != (BINS, 64) or len(x) == 0:
        raise ValueError("Expected an array of shape [N,8,64]")
    missing = np.isnan(x)
    if (
        np.isinf(x).any()
        or (x < 0).any()
        or (missing.any(2) != missing.all(2)).any()
        or (missing.any(2).sum(1) > 1).any()
    ):
        raise ValueError(
            "Expected non-negative magnitudes with at most one whole bin missing per window"
        )
    with np.load(WEIGHTS, allow_pickle=False) as d:
        if d["version"] != 1 or d["bins"] != BINS or d["labels"].tolist() != LABELS:
            raise ValueError("Incompatible model version")
        prep = Scaling.__new__(Scaling)
        for k in ("mask", "mean", "std", "median"):
            setattr(prep, k, d["prep_" + k])
        signal = prep(x)
        f = features(signal[:, :, :-1])
        f -= d["offset"]
        f /= d["scale"]
        prob = softmax(f @ d["coef"].T + d["bias"], axis=1)
        net = Net(signal.shape[2])
        net.load_state_dict(
            {k[4:]: torch.from_numpy(d[k]) for k in d.files if k.startswith("net_")}
        )
        cnn = predict((net.eval(), d["mean"], d["std"]), signal)
        return {"prob": prob, "cnn": cnn, "template": d["templates"][prob.argmax(1)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "source", type=Path, nargs="?", default=Path("models/example.npz")
    )
    parser.add_argument("--output", type=Path, default=Path("predictions.npz"))
    args = parser.parse_args()
    with np.load(args.source, allow_pickle=False) as data:
        out = infer(data["x"])
    np.savez(args.output, **out)
    print(f"Saved {len(out['prob'])} window(s) to {args.output}")
    print(
        "First prediction", LABELS[out["prob"][0].argmax()], float(out["prob"][0].max())
    )
