"""Build one-second, causal windows. No camera metadata in the signal tensor."""

import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

BINS = 8
LABELS = [
    "Standing",
    "Stand → sit",
    "Stand → lie",
    "Sitting",
    "Sit → stand",
    "Sit → lie",
    "Lying",
    "Lie → sit",
    "Lie → stand",
]
STILL = [0, 3, 6]


def split(project):
    if project["source_session"] == "test_data":
        return "test"
    if "REMOTE_148" in project["devices"]:
        return "validation"
    return "train"


def magnitude(real, imag):
    if np.shape(real) != np.shape(imag):
        raise ValueError("Unequal CSI components")
    return np.hypot(real, imag)


def stable(y, t):
    """All frames in (t-1s,t] must share a stable label and have continuous history."""
    start = np.searchsorted(t, t - 1000, side="right")
    changes = np.r_[0, np.cumsum(np.diff(y) != 0)]
    gaps = np.r_[0, np.cumsum(np.diff(t) > 200)]
    return (
        (start > 0)
        & np.isin(y, STILL)
        & (changes == changes[start])
        & (gaps == gaps[np.maximum(start - 1, 0)])
    )


def windows(t, values, endpoints):
    edges = endpoints[:, None] + np.linspace(-1000, 0, BINS + 1)
    idx = np.searchsorted(t, edges, side="right")
    n = np.diff(idx)
    out = np.full((*n.shape, values.shape[1]), np.nan, dtype=np.float32)
    # Vectorize the common small packet counts, keeping median exact.
    for size in np.unique(n[n > 0]):
        rows, cols = np.where(n == size)
        for a in range(0, len(rows), 8192):
            r, c = rows[a : a + 8192], cols[a : a + 8192]
            packets = values[idx[r, c, None] + np.arange(size)]
            out[r, c] = np.median(packets, axis=1)
    left, right = idx[:, 0], idx[:, -1]
    good = (n == 0).sum(1) <= BINS * 0.2
    if t.size:
        gaps = np.r_[0, np.cumsum(np.diff(t) > 200)]
        first = left.clip(max=len(t) - 1)
        last = np.maximum(0, right - 1)
        good &= (
            (gaps[first] == gaps[last])
            & (t[first] - edges[:, 0] <= 200)
            & (edges[:, -1] - t[last] <= 200)
        )
    return out, good


class Scaling:
    """Fit only on accepted training windows. Final feature is a missing-bin flag."""

    def __init__(self, x):
        a = x.reshape(-1, x.shape[-1])
        self.mask = np.nanmax(np.abs(a), axis=0) > 0
        a = a[:, self.mask]
        self.median = np.nanmedian(a, axis=0)
        self.mean = np.nanmean(a, axis=0, dtype=np.float64).astype("f")
        self.std = np.nanstd(a, axis=0, dtype=np.float64).clip(min=1e-5).astype("f")

    def __call__(self, x):
        a = x[..., self.mask]
        missing = np.isnan(a)
        return np.concatenate(
            (
                (np.where(missing, self.median, a) - self.mean) / self.std,
                missing.any(-1, keepdims=True),
            ),
            axis=-1,
        )


def read_packets(path, device):
    streams = []
    rejected = 0
    for batch in pq.ParquetFile(path).iter_batches(32768):
        b = batch.filter(batch["device_id"].to_numpy(zero_copy_only=False) == device)
        keep = (b["csi_real"].value_lengths().to_numpy() == 64) & (
            b["csi_imag"].value_lengths().to_numpy() == 64
        )
        rejected += int((~keep).sum())
        b = b.filter(keep)

        def bins(name, b=b):
            return b[name].flatten().to_numpy().reshape(-1, 64)

        a = magnitude(bins("csi_real"), bins("csi_imag"))
        rows = np.column_stack(
            [b["pc_ts_ms"].to_numpy(), b["seq"].to_numpy(), a, b["rssi"].to_numpy()]
        )
        finite = np.isfinite(rows).all(1)
        rejected += int((~finite).sum())
        streams.append(rows[finite])
    return np.concatenate(streams), rejected


def recording(project, step=5):
    name = project["project_id"] + ".parquet"
    device = min(project["devices"])
    packets, rejected = read_packets(Path("data/raw_csi") / name, device)
    frames = pq.read_table(Path("data/frames") / name)

    def col(name):
        return frames[name].to_numpy()

    t = col("wall_ms")
    y = np.where(col("in_keep_range"), col("label"), -1)
    joints = (
        frames["keypoints"]
        .combine_chunks()
        .flatten()
        .to_numpy()
        .reshape(-1, 17, 3)
        .copy()
    )
    joints[
        ~np.isfinite(joints).all(2)
        | (joints[:, :, :2] < 0).any(2)
        | (joints[:, :, 2] < 0.3)
    ] = 0
    pt = packets[:, 0]
    report = {
        "project": project["project_id"],
        "split": split(project),
        "device": device,
        "frames": len(y),
        "excluded": int(sum(y < 0)),
        "packets": len(pt),
        "malformed": rejected,
        "resets": int(sum(np.diff(packets[:, 1]) < 0)),
        "duplicates": int(sum(np.diff(pt) == 0)),
        "reordered": int(sum(np.diff(pt) < 0)),
        "frame_restarts": int(sum(np.diff(col("frame_idx")) <= 0)),
        "gaps": int(sum(np.diff(pt) > 200)),
        "frame_gaps": int(sum(np.diff(t) > 200)),
    }
    assert np.all(np.diff(t) > 0), name
    order = np.argsort(pt, kind="stable")
    pt = pt[order]
    pts = np.arange(0, len(t), step)
    pts = pts[y[pts] >= 0]
    x, ok = windows(pt, packets[order, 2:].astype("f"), t[pts])
    # Do not straddle recording cuts or sequence resets.
    boundaries = np.r_[
        t[0], t[1:][np.diff(t) > 200], pt[1:][np.diff(packets[:, 1]) < 0]
    ]
    cuts = np.sort(boundaries)
    ok &= np.searchsorted(cuts, t[pts], side="right") == np.searchsorted(
        cuts, t[pts] - 1000, side="right"
    )
    good = stable(y, t)[pts]
    report.update(
        candidates=np.bincount(y[pts], minlength=9).tolist(),
        accepted=np.bincount(y[pts][ok], minlength=9).tolist(),
        start=t[0],
        end=t[-1],
    )
    return {
        "x": x[:, :, :-1],
        "rssi": x[:, :, -1:],
        "y": y[pts],
        "j": joints[pts],
        "t": t[pts],
        "good": ok,
        "stable": good,
    }, report


if __name__ == "__main__":
    projects = json.loads(Path("data/manifest.json").read_text())
    Path("runs").mkdir(exist_ok=True)
    audit = []
    for i, p in enumerate(projects):
        examples, report = recording(p)
        np.savez(f"runs/block{i:02}.npz", **examples)
        audit.append(report)
        print(
            i,
            report["split"],
            sum(report["accepted"]),
            sum(report["candidates"]),
            flush=True,
        )
    for a in audit:
        for b in audit:
            if a["split"] != b["split"] and a["device"] == b["device"]:
                assert a["end"] < b["start"] - 1000 or b["end"] < a["start"] - 1000
    Path("web/audit.json").write_text(json.dumps(audit, indent=2))
