"""Evaluate frozen models and build a browser replay. Run after training."""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import torch

from .data import LABELS, recording
from .pose import JOINTS, measure, predict, predict_baselines
from .posture import controls, evaluate, features, load, scores


def predict_radio(prep, clf, model, raw):
    """The sole inference interface takes radio magnitudes, never reference data."""
    x = prep(raw)
    return x, clf.predict_proba(features(x[:, :, :-1])), predict(model, x)


def group_interval(numerator, denominator, groups):
    rng = np.random.default_rng(42)
    units = np.unique(groups)
    draws = rng.integers(len(units), size=(2000, len(units)))

    def total(values):
        return np.array([values[groups == g].sum() for g in units])[draws].sum(1)

    return np.percentile(total(numerator) / total(denominator), [2.5, 97.5]).tolist()


def excerpt(t, y, transition, ok=None):
    """First complete transition with two seconds of context and high coverage."""
    good = np.ones(len(t), bool) if ok is None else ok
    starts = np.flatnonzero((y == transition) & np.r_[True, np.diff(y) != 0])
    candidates = []
    for i in starts:
        ids = np.flatnonzero((t >= t[i] - 2100) & (t <= t[i] + 6200))
        if len(ids) < 80 or np.max(np.diff(t[ids])) > 110 or not good[ids[0]]:
            continue
        if y[ids[0]] == transition or y[ids[-1]] == transition:
            continue
        if np.all(good[ids]):
            return ids
        candidates.append(ids)
    if not candidates:
        raise ValueError(f"No clip for {transition}")
    return max(candidates, key=lambda ids: good[ids].mean())


def export(models, templates):
    projects = json.loads(Path("data/manifest.json").read_text())
    clips = []
    for group, directions in [(28, [1, 4]), (29, [2, 8]), (30, [5, 7]), (31, [1])]:
        p = projects[group]
        d, _ = recording(p, step=1)
        t, y, ok = d["t"], d["y"], d["good"]
        print("Replay", group, len(t), flush=True)
        for action in directions:
            idx = excerpt(t, y, action, ok)
            # Non-overlapping wrong-action inputs drawn only from the same test recording.
            rng = np.random.default_rng(400 + action)
            donors = np.array(
                [
                    rng.choice(
                        np.flatnonzero(ok & (y != y[i]) & (np.abs(t - t[i]) > 1000))
                    )
                    for i in idx
                ]
            )
            ids = np.r_[idx, donors]
            x, prob, pose = predict_radio(*models, d["x"][ids])
            heat = np.clip((x[:, :, :-1].transpose(0, 2, 1) + 2.5) * 51, 0, 255).astype(
                "uint8"
            )

            inputs = []
            for row, k in enumerate(ids):
                if not ok[k]:
                    inputs.append(None)
                    continue
                inputs.append(
                    {
                        "time": t[k],
                        "heat": heat[row].tolist(),
                        "pose": pose[row].astype(float).round(2).tolist(),
                        "prob": prob[row].round(7).tolist(),
                    }
                )

            frames = [
                {
                    "time": t[i],
                    "label": int(y[i]),
                    "reference": d["j"][i].astype(float).round(4).tolist(),
                    "actual": inputs[n],
                    "mismatch": inputs[n + len(idx)],
                }
                for n, i in enumerate(idx)
            ]
            clips.append(
                {
                    "name": f"Recording {group - 27:02} · Clip {directions.index(action) + 1}",
                    "project": p["project_id"],
                    "bounds": [250, 0, 1050, 750],
                    "frames": frames,
                }
            )
    save(
        "replay",
        {
            "labels": LABELS,
            "clips": clips,
            "templates": templates.astype(float).round(2).tolist(),
        },
    )


def save(name, data):
    Path("web/" + name + ".json").write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":"))
    )


def evaluate_part(part, fitted, choice, models, base, seeds):
    d = load(part)
    y, g, j = d["y"], d["group"], d["j"]
    post, probabilities = evaluate(fitted, d)
    x, prob, pose = predict_radio(*models, d["x"])
    assert np.allclose(prob, probabilities[choice])
    actions = prob.argmax(1)
    other, same = controls(y, g)
    guesses = predict_baselines(base, features(x[:, :, :-1]), actions)
    guesses.update(
        {
            "Temporal CNN": pose,
            "CNN · mismatched": pose[other],
            "CNN · same action": pose[same],
        }
    )
    metrics = [
        dict(name=name, **measure(guess, j, y)) for name, guess in guesses.items()
    ]
    print(part, [(m["name"], round(m["pck"], 3)) for m in metrics], flush=True)
    per_group = []
    for k in np.unique(g):
        rows = g == k
        per_group.append(
            {
                "group": int(k),
                "posture": scores(y[rows], actions[rows], list(range(9))),
                "pose": measure(pose[rows], j[rows], y[rows]),
            }
        )
    values = np.array([r["pose"]["visible"] for r in per_group])
    pck = np.array([r["pose"]["pck"] for r in per_group])
    ci = {
        "pck": group_interval(pck * values, values, np.unique(g)),
        "accuracy": group_interval(actions == y, np.ones(len(y)), g),
    }
    # Whole-recording bootstrap. Keep all nine labels in every replicate.
    cms = np.array([r["posture"]["confusion"] for r in per_group])
    draws = np.random.default_rng(42).integers(len(cms), size=(2000, len(cms)))
    pooled = cms[draws].sum(axis=1)
    denom = pooled.sum(1) + pooled.sum(2)
    f1 = 2 * np.diagonal(pooled, axis1=1, axis2=2) / np.maximum(1, denom)
    ci["macroF1"] = np.percentile(f1.mean(1), [2.5, 97.5]).tolist()
    audit = json.loads(Path("web/audit.json").read_text())
    coverage = len(y) / sum(
        sum(row["candidates"]) for row in audit if row["split"] == part
    )
    joints = [
        {"name": name, "pck": score}
        for name, score in zip(JOINTS, metrics[3]["byJoint"])
    ]
    info = {
        "posture": post,
        "pose": metrics,
        "joints": joints,
        "confusion": scores(y, actions, list(range(9)))["confusion"],
        "recordings": len(per_group),
        "windows": len(y),
        "coverage": coverage,
        "selected": choice,
        "groups": per_group,
        "interval95": ci,
        "controls": {
            "otherChanged": int(sum(y[other] != y)),
            "withinChanged": int(sum(same != np.arange(len(y)))),
        },
        "seeds": [
            {"seed": s, "loss": h, "pck": measure(predict(model, x), j, y)["pck"]}
            for s, (model, h) in seeds.items()
        ],
    }
    np.savez(
        f"runs/{part}.npz",
        t=d["t"],
        group=g,
        predicted=pose,
        probability=prob,
        other=other,
        same=same,
    )
    return info


def main():
    torch.set_num_threads(1)
    fitted, choice, _ = joblib.load("runs/posture.joblib")
    clf = next(
        model
        for task, name, _, model in fitted[2]
        if task == "All actions" and name == choice
    )
    seeds = {s: joblib.load(f"runs/pose{s}.joblib") for s in (42, 43, 44)}
    models = fitted[0], clf, seeds[42][0]
    joblib.dump(models, "runs/inference.joblib")
    base = joblib.load("runs/base.joblib")
    for part in ["validation", "test"]:
        result = evaluate_part(part, fitted, choice, models, base, seeds)
        if part == "validation":
            save("validation", result)
        else:
            samples = load("test")["x"][:101]
            times = []
            for sample in samples:
                start = time.perf_counter()
                predict_radio(*models, sample[None])
                times.append(1000 * (time.perf_counter() - start))
            result["latencyMsP50P95"] = np.percentile(times[1:], [50, 95]).tolist()
            save("results", result)
    from .infer import release

    release(models, base[1], samples[:1])
    export(joblib.load("runs/inference.joblib"), base[1])


if __name__ == "__main__":
    main()
