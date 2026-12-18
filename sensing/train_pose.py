"""Fit the three seeded CNNs and the pose baselines."""

import torch

if __name__ == "__main__":
    import joblib

    from .pose import fit, fit_baselines
    from .posture import features, load

    torch.set_num_threads(1)
    (prep, _, _), _, _ = joblib.load("runs/posture.joblib")
    d, v = load("train"), load("validation")
    x, vx = prep(d["x"]), prep(v["x"])
    for seed in [42, 43, 44]:
        model, history = fit(x, d["j"], vx, v["j"], seed)
        joblib.dump((model, history), f"runs/pose{seed}.joblib")
    base = fit_baselines(features(x[:, :, :-1]), d["y"], d["j"])
    joblib.dump(base, "runs/base.joblib")
