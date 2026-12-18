"""Reproduce the independent WiRe-Breath analysis. See docs/breath.md."""

import argparse
import io
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy import fft, signal
from scipy.io import loadmat
from threadpoolctl import threadpool_limits

from sensing.fetch import verified

FS = 50
DURATION = 30
GRID = np.arange(FS * DURATION) / FS
BANDPASS = signal.butter(2, [0.1, 0.5], fs=FS, btype="bandpass", output="sos")


def estimate(time, csi_abs):
    """Analyze a complete segment using CSI alone. No labels or waveform inputs."""
    t = np.asarray(time, dtype=float)
    a = np.asarray(csi_abs)
    if t.ndim != 1 or a.ndim != 2 or len(t) != len(a):
        raise ValueError("Expected a time × channel amplitude array")
    empty = {"rate": None, "trace": [], "spectrum": []}
    if (
        len(t) < 2
        or not np.isfinite(t).all()
        or np.any(np.diff(t) <= 0)
        or abs(t[0]) > 0.05
        or t[-1] < GRID[-1] - 0.05
    ):
        return dict(empty, reason="Invalid or incomplete CSI timestamps")

    # Bound interpolation by both the worst outage and total missing time.
    stop = np.searchsorted(t, GRID[-1]) + 1
    t, a = t[:stop], a[:stop]
    steps = np.diff(t)
    missing = (steps[steps > 2.5 / FS] - 1 / FS).sum()
    if steps.max() > 1 or missing > 1.5:
        return dict(empty, reason="Excessive CSI gaps")

    a = a[:, np.isfinite(a).all(axis=0)]
    a = a[:, np.ptp(a, axis=0) > 0]
    if a.shape[1] < 10:
        return dict(empty, reason="Too few varying channels")
    traces = np.array([np.interp(GRID, t, channel) for channel in a.T])
    detrended = signal.detrend(traces, axis=1)
    filtered = signal.sosfiltfilt(BANDPASS, detrended, axis=1)
    # 60 seconds of FFT bins interpolate the 30-second spectrum to 1 bpm.
    windowed = filtered * np.hanning(len(GRID))
    power = np.abs(fft.rfft(windowed, n=FS * 60, axis=1)[:, 6:31]) ** 2
    usable = power.sum(axis=1) > 1e-16
    power, filtered = power[usable], filtered[usable]
    if len(power) < 10:
        return dict(empty, reason="Insufficient band energy")

    relative = power / power.sum(axis=1, keepdims=True)
    contrast = relative.max(axis=1) / np.maximum(np.median(relative, axis=1), 1e-15)
    best = np.argsort(contrast)[-10:]
    combined = np.median(relative[best], axis=0)
    peak = np.argmax(combined)
    agreement = int((np.abs(relative[best].argmax(axis=1) - peak) <= 2).sum())
    ratio = combined[peak] / max(np.median(combined), 1e-15)
    reason = ""
    if agreement < 6:
        reason = f"Only {agreement} of 10 channel peaks agree"
    elif ratio < 4:
        reason = "Weak spectral peak"

    # Plot the strongest channel rather than averaging opposite phases.
    trace = filtered[best[-1], ::5]
    return {
        "rate": int(peak + 6) if not reason else None,
        "reason": reason,
        "agreement": agreement,
        "ratio": round(float(ratio), 3),
        "trace": (trace / np.max(np.abs(trace))).round(4).tolist(),
        "spectrum": (combined / combined[peak]).round(5).tolist(),
    }


def reference_rate(gt_time, gt_signal):
    """Use positive waveform peaks on the independent reference clock."""
    t, y = np.asarray(gt_time, dtype=float), np.asarray(gt_signal, dtype=float)
    if (
        t.ndim != 1
        or y.shape != t.shape
        or len(t) < 4
        or not np.isfinite(t).all()
        or not np.isfinite(y).all()
        or np.any(np.diff(t) <= 0)
        or np.diff(t).max() > 0.1
        or abs(t[0]) > 0.1
        or t[-1] < DURATION - 0.1
        or np.ptp(y) == 0
    ):
        return None
    inside = (t >= 0) & (t < DURATION)
    t, y = t[inside], signal.detrend(y[inside])
    prominence = 0.35 * np.ptp(np.percentile(y, [5, 95]))
    peaks, _ = signal.find_peaks(
        y, prominence=prominence, distance=round(2 / np.median(np.diff(t)))
    )
    intervals = np.diff(t[peaks])
    valid = intervals[(intervals >= 2) & (intervals <= 10)]
    return float(60 / np.median(valid)) if len(valid) >= 3 else None


def summarize(rows, median):
    """Accumulate paired absolute errors and reference coverage by trial."""
    totals = defaultdict(lambda: np.zeros(4))
    for row in rows:
        counts = totals[row["trial"]]
        ref, pred = row["reference"], row["rate"]
        if ref is not None:
            counts[0] += 1
            if pred is not None:
                counts[1:] += [1, abs(pred - ref), abs(median - ref)]
    groups = np.array(list(totals.values())).reshape(-1, 4)
    valid, accepted, error, baseline = groups.sum(axis=0)
    return {
        "trials": len(groups),
        "total": len(rows),
        "valid": int(valid),
        "accepted": int(accepted),
        "mae": error / accepted if accepted else None,
        "baseline": baseline / accepted if accepted else None,
        "median": median,
        "rejected": dict(
            Counter(r["reason"] for r in rows if r["rate"] is None and r.get("reason"))
        ),
        "ci95": bootstrap(groups) if len(groups) >= 2 and accepted else {},
    }


def bootstrap(groups):
    """Trial-level percentile intervals. Keep the development median fixed."""
    rng = np.random.default_rng(42)
    draw = rng.integers(len(groups), size=(2000, len(groups)))
    valid, n, error, baseline = groups[draw].sum(axis=1).T

    def bounds(a, b):
        keep = b > 0
        return np.percentile(a[keep] / b[keep], [2.5, 97.5]).tolist()

    return {
        "coverage": bounds(n, valid),
        "mae": bounds(error, n),
        "baseline": bounds(baseline, n),
        "difference": bounds(error - baseline, n),
    }


def process(data):
    """Keep metadata and reference waveform outside the estimator."""
    meta = data["metadata"]
    t, amplitudes = data["time"], data["csi_abs"]
    if amplitudes.shape != (1500, 234) or t.shape != (1500,):
        raise ValueError(f"Unexpected CSI dimensions in {meta['file_name']}")
    result = estimate(t, amplitudes)
    subject = meta["subject_id"]
    if subject != "05":
        del result["trace"], result["spectrum"]
    return dict(
        segment=int(meta["segment_id"]),
        trial=meta["file_name"].rsplit("_seg", 1)[0],
        subject=subject,
        posture=meta["posture"],
        condition=meta["environment"],
        duration=float(t[-1] - t[0]),
        maxGap=float(np.diff(t).max()),
        reference=reference_rate(data["gt_time"], data["gt_signal"]),
        **result,
    )


def training_median(rows):
    return float(
        np.median([r["reference"] for r in rows if r["reference"] is not None])
    )


def breakdown(rows, median):
    scores = summarize(rows, median)
    scores["conditions"] = {
        label: summarize([r for r in rows if r["condition"] == label], median)
        for label in ("Quiet", "Interference")
    }
    return scores


def evaluate(path):
    spec = json.loads(Path("data.lock.json").read_text())["files"]["wire.zip"]
    if not verified(path, spec):
        raise ValueError(f"{path} does not match the pinned WiRe-Breath v1 archive")
    by_subject = defaultdict(list)
    with zipfile.ZipFile(path) as archive:
        files = sorted(f for f in archive.namelist() if f.endswith(".mat"))
        for file in files:
            mat = loadmat(
                io.BytesIO(archive.read(file)),
                simplify_cells=True,
                variable_names=["time", "csi_abs", "gt_time", "gt_signal", "metadata"],
            )
            row = process(mat)
            rows = by_subject[row["subject"]]
            row["id"] = f"{len(rows) + 1:02} · {row['posture']}"
            rows.append(row)
    development = by_subject["01"] + by_subject["02"] + by_subject["03"]
    validation, test = by_subject["04"], by_subject["05"]
    all_rows = development + validation + test
    if len(all_rows) != 467:
        raise ValueError("Incomplete WiRe-Breath study")
    median = training_median(development)
    # No CSI model to refit. Recompute the constant predictor inside each fold.
    folds = {
        subject: breakdown(
            rows, training_median([r for r in all_rows if r["subject"] != subject])
        )
        for subject, rows in by_subject.items()
    }
    return dict(
        **breakdown(test, median),
        segments=test,
        development=breakdown(development, median),
        validation=breakdown(validation, median),
        folds=folds,
        otherSegments=development + validation,
        sha256=spec["sha256"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/wire.zip"))
    args = parser.parse_args()
    with threadpool_limits(limits=1):
        report = evaluate(args.archive)
    Path("web/breath.json").write_text(
        json.dumps(report, allow_nan=False, separators=(",", ":"))
    )
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("segments", "otherSegments")},
            indent=2,
        )
    )
