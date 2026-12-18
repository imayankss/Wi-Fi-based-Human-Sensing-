"""Posture benchmarks, independent of any joint annotations."""

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .data import STILL, Scaling


def load(part):
    blocks = []
    for i, row in enumerate(json.loads(Path("web/audit.json").read_text())):
        if row["split"] != part:
            continue
        with np.load(f"runs/block{i:02}.npz") as data:
            ok = data["good"]
            blocks.append(
                dict(
                    group=np.full(ok.sum(), i),
                    **{k: data[k][ok] for k in ("x", "rssi", "y", "t", "j", "stable")},
                )
            )
    return {key: np.concatenate([b[key] for b in blocks]) for key in blocks[0]}


def features(x):
    return np.hstack([x.mean(1), x.std(1), np.abs(np.diff(x, axis=1)).mean(1)])


def controls(y, group):
    """Different-action donor sampling with replacement and within-label derangements."""
    rng = np.random.default_rng(93)
    other, same = np.arange(len(y)), np.arange(len(y))
    for g in np.unique(group):
        here = group == g
        for c in np.unique(y[here]):
            ids = rng.permutation(np.flatnonzero(here & (y == c)))
            pool = np.flatnonzero(here & (y != c))
            if len(pool):
                other[ids] = rng.choice(pool, len(ids))
            same[ids] = np.roll(ids, 1)
    return other, same


def scores(y, pred, labels):
    p, r, f, n = precision_recall_fscore_support(
        y, pred, labels=labels, zero_division=0
    )
    return {
        "accuracy": float(np.mean(y == pred)),
        "f1": float(f.mean()),
        "precision": p.tolist(),
        "recall": r.tolist(),
        "support": n.tolist(),
        "confusion": confusion_matrix(y, pred, labels=labels).tolist(),
    }


def inputs(x, rssi):
    return {
        "CSI": features(x[:, :, :-1]),
        "RSSI": features(rssi[:, :, :1]),
        "Mask": x[:, :, -1],
    }


def train(data):
    prep = Scaling(data["x"])
    rprep = Scaling(data["rssi"])
    vals = inputs(prep(data["x"]), rprep(data["rssi"]))
    fits = []
    for task in ["Stable", "All actions"]:
        keep = data["stable"] if task == "Stable" else np.ones(len(data["y"]), bool)
        y = data["y"][keep]
        assert len(np.unique(y)) == (3 if task == "Stable" else 9)

        def logistic():
            return make_pipeline(
                StandardScaler(),
                LogisticRegression(
                    C=0.1, class_weight="balanced", max_iter=350, tol=0.0005
                ),
            )

        for name, key, model in [
            ("Majority", "CSI", DummyClassifier(strategy="most_frequent")),
            ("RSSI only", "RSSI", logistic()),
            ("Missing bins", "Mask", logistic()),
            ("CSI logistic", "CSI", logistic()),
            (
                "CSI forest",
                "CSI",
                RandomForestClassifier(
                    n_estimators=48,
                    max_depth=12,
                    class_weight="balanced",
                    max_samples=min(10000, len(y)),
                    random_state=42,
                    n_jobs=1,
                ),
            ),
        ]:
            fits.append((task, name, key, model.fit(vals[key][keep], y)))
            print(task, name, len(y), flush=True)
    return prep, rprep, fits


def evaluate(fitted, data):
    prep, rprep, fits = fitted
    vals = inputs(prep(data["x"]), rprep(data["rssi"]))
    report = []
    probs = {}
    for task, name, key, model in fits:
        keep = data["stable"] if task == "Stable" else np.ones(len(data["y"]), bool)
        y = data["y"][keep]
        prob = model.predict_proba(vals[key][keep])
        labels = STILL if task == "Stable" else list(range(9))
        pred = model.classes_[prob.argmax(1)]
        report.append(dict(task=task, name=name, **scores(y, pred, labels)))
        if task == "All actions":
            probs[name] = prob
        if name.startswith("CSI"):
            other, _ = controls(y, data["group"][keep])
            report.append(
                dict(
                    task=task,
                    name=name + " · mismatched",
                    **scores(y, pred[other], labels),
                )
            )
    return report, probs


if __name__ == "__main__":
    d = load("train")
    # Compare signal change and transition annotations on the development set only.
    motion = np.nanmean(np.abs(np.diff(d["x"], axis=1)), axis=(1, 2))
    for status in [True, False]:
        print(
            "stable",
            status,
            "median temporal change",
            np.nanmedian(motion[d["stable"] == status]),
            flush=True,
        )
    fitted = train(d)
    val, _ = evaluate(fitted, load("validation"))
    choice = max(
        (
            row
            for row in val
            if row["task"] == "All actions"
            and row["name"] in ["CSI forest", "CSI logistic"]
        ),
        key=lambda r: r["f1"],
    )["name"]
    for row in val:
        print(row["task"], row["name"], round(row["f1"], 3))
    joblib.dump((fitted, choice, val), "runs/posture.joblib")
