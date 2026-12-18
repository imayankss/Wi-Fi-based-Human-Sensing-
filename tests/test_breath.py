"""Synthetic checks for the independent 30-second breathing experiment."""

import json
from pathlib import Path

import numpy as np
import pytest

from sensing.breath import estimate, process, reference_rate, summarize

TIME = np.arange(1500) / 50
SIGNAL = 3 + np.sin(2 * np.pi * TIME * 0.25)
CSI = SIGNAL[:, None] * np.arange(1, 13)


def test_tone_survives_gain_trend_flat_channels_and_invalid_channels():
    amplitudes = np.column_stack([CSI + TIME[:, None], TIME * 0, TIME * np.nan])
    result = estimate(TIME, amplitudes)
    assert result["rate"] == 15
    assert result["agreement"] == 10
    assert np.argmax(result["spectrum"]) + 6 == 15
    assert len(result["spectrum"]) == 25
    assert len(result["trace"]) == 300
    assert max(map(abs, result["trace"])) == 1.0


def test_full_segment_uses_actual_time_not_assumed_row_number():
    t = TIME * 1.2
    amplitudes = np.tile(np.sin(2 * np.pi * 0.30 * t[:, None]), (1, 10))
    assert estimate(t, amplitudes)["rate"] == 18


def test_flat_or_misaligned_input_cannot_create_rate():
    assert estimate(TIME, np.ones_like(CSI))["rate"] is None
    with pytest.raises(ValueError, match="time"):
        estimate(TIME, CSI.T)


def test_large_gap_and_reversed_time_fail_closed():
    for t in (TIME + (TIME > 10) * 2, TIME[::-1]):
        result = estimate(t, CSI)
        assert result["rate"] is None
        assert result["reason"]


def test_disagreeing_peaks_fail_closed():
    frequencies = np.repeat([0.14, 0.27, 0.42], [4, 3, 3])
    result = estimate(TIME, np.sin(2 * np.pi * TIME[:, None] * frequencies))
    assert result["rate"] is None
    assert result["agreement"] < 6


def test_reference_uses_own_clock_and_needs_three_intervals():
    assert reference_rate(TIME[::2], SIGNAL[::2]) == pytest.approx(15)
    assert reference_rate(TIME, TIME * 0) is None
    assert reference_rate(TIME, np.sin(2 * np.pi * TIME / 10)) is None


def test_coverage_and_baseline_use_the_same_eligible_pairs():
    rows = [
        {"trial": "a", "reference": 14, "rate": 16},
        {"trial": "a", "reference": None, "rate": 18},
        {"trial": "b", "reference": 11, "rate": None},
    ]
    scores = summarize(rows, median=19)
    assert (scores["accepted"], scores["valid"], scores["total"]) == (1, 2, 3)
    assert scores["mae"] == 2
    assert scores["baseline"] == 5
    assert summarize(rows[1:], median=19)["mae"] is None


def test_held_out_export_is_complete_and_baseline_uses_development_only():
    report = json.loads(Path("web/breath.json").read_text())
    rows, rest = report["segments"], report["otherSegments"]
    assert len(rows) == len({r["id"] for r in rows}) == 57
    assert {r["subject"] for r in rows} == {"05"}
    assert {r["subject"] for r in rest} == {"01", "02", "03", "04"}
    assert {r["condition"] for r in rows} == {"Quiet", "Interference"}
    assert not {r["trial"] for r in rows} & {r["trial"] for r in rest}
    assert len(rows + rest) == 467
    median = np.median(
        [
            r["reference"]
            for r in rest
            if r["subject"] != "04" and r["reference"] is not None
        ]
    )
    for key, value in summarize(rows, median).items():
        assert report[key] == value
    for row in rows:
        if row["rate"] is not None:
            assert len(row["trace"]) == 300
            assert len(row["spectrum"]) == 25
            assert 6 + np.argmax(row["spectrum"]) == row["rate"]
        else:
            assert row["reason"]


def test_changing_reference_preserves_prediction_and_plots():
    meta = {
        "file_name": "trial_seg001.mat",
        "subject_id": "05",
        "posture": "Sitting",
        "environment": "Quiet",
        "segment_id": 1,
    }
    data = {
        "metadata": meta,
        "time": TIME,
        "csi_abs": np.tile(SIGNAL[:, None], (1, 234)),
        "gt_time": TIME,
        "gt_signal": SIGNAL,
    }
    original = process(data)
    data["gt_signal"] = np.zeros_like(TIME)
    changed = process(data)
    assert original.pop("reference") == pytest.approx(15)
    assert changed.pop("reference") is None
    assert original == changed


def test_selector_labels_start_with_unique_two_digit_index():
    rows = json.loads(Path("web/breath.json").read_text())["segments"]
    assert [r["id"] for r in rows] == [
        f"{i:02} · {r['posture']}" for i, r in enumerate(rows, 1)
    ]
