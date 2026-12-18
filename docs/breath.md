# Breathing from recorded Wi-Fi

On held-out participant 05, the estimator returned a rate on **55 of 57 reference-valid segments (96.5%)**. Mean absolute error was **1.21 breaths/min**, compared with **2.16** for a constant guess of 14.89 on the same 55 segments. Both rejections occurred during motion interference. All 57 reference waveforms passed the interval checks.

| Participant 05 | Trials | Accepted / valid | CSI MAE | Constant MAE |
|---|---:|---:|---:|---:|
| Quiet | 8 | 24 / 24 | 0.49 | 2.46 |
| Motion interference | 8 | 31 / 33 | 1.77 | 1.93 |
| Combined | 16 | 55 / 57 | 1.21 | 2.16 |

The clearest gain was in quiet conditions. With interference, the paired 95% interval for CSI error minus constant error ranged from −1.06 to +0.51 breaths/min. The largest accepted error was in the first Sitting interference segment. Eight channel peaks agreed on a neighborhood around 14 breaths/min while the waveform indicated 22.22. Agreement can reflect periodic motion from another source. The third Foetus interference segment had a weak peak and the second Yearner interference segment had only four agreeing channels. The selector numbers files in order across the participant. The exported `trial` and `segment` fields identify the original file.

For the combined test set, 95% trial bootstrap intervals were 92.3–100% for coverage, 0.72–1.80 for CSI MAE, 1.64–2.78 for constant MAE and −1.73 to −0.20 for the paired difference. Resampling with replacement used 2,000 draws of 16 whole trials with seed 42 and fixed development median. Each draw pooled eligible segments and both methods used the same cases. Endpoints are the 2.5th and 97.5th percentiles. These intervals describe trial variation within one person. Rooms and participants are confounded. New-room performance remains unknown.

## Independent experiment

The recordings here are separate from the pose dataset. This offline experiment estimates respiratory frequency only. It has no clinical validation and cannot support health decisions.

1. Keep all segments from each trial together, using the filename up to the segment suffix as the trial key. Overlap is substantial. In the first two Room1 participant 01 Foetus interference files, the last 1,200 CSI rows of the first are identical to the first 1,200 of the second.
2. Use participants 01–03 for development, 04 for validation and 05 for test. The control predicts the median of all 383 valid development references, including those on which the CSI estimator abstained. Validation returned 20 of 25 rates with MAE 2.59 versus 7.00 for that control.
3. Verify the archive checksum, then read each MATLAB array with SciPy. Each CSI amplitude matrix had 1,500 timestamped rows and 234 channels. Actual spans ranged from 30.70 to 36.68 s. Seventy-four files had a gap longer than 0.5 s somewhere in the recording. Use the first 30 s on each relative clock. For CSI, require increasing timestamps, at most 50 ms of endpoint mismatch at the start or shortfall at the end, no gap over 1 s and at most 1.5 s total missing time. For steps above 50 ms, count the excess over 20 ms as missing. Interpolate linearly to 50 Hz.
4. Discard flat, nonfinite or negligible-energy channels. Linearly detrend and apply a second-order Butterworth bandpass from 0.10 to 0.50 Hz in both directions. This requires the completed segment. Compute Hann-windowed power on a zero-padded 60 s FFT grid. The plot spans 6–30 breaths/min at 1-unit steps. The underlying 30 s resolution is about 2 breaths/min.
5. Normalize each channel by total in-band power. Select ten by peak-to-median power ratio, take the pointwise median and find its maximum. Require at least six individual peaks within ±2 breaths/min of that maximum and a combined peak-to-median ratio of at least four. The displayed trace shows the top-ranked filtered channel sampled at 10 Hz and scaled by its maximum absolute value. The displayed spectrum shows the combined curve scaled to unit peak.
6. Derive the reference separately. On the detrended respiratory waveform, use positive peaks of prominence at least 35% of the 95th–5th percentile range and at least 2 s apart. Divide 60 by the median of at least three intervals in [2, 10] seconds using waveform timestamps. The CSI estimator never sees this signal, participant, posture or condition.

Visual peak counts on development waveforms supported this choice. Participant 01 Foetus interference segments 001 and 004 and quiet segment 004 showed 10, 9 and 9 maxima in the first 30 s, matching the automated counts. The only two reference failures each had three peaks and thus only two intervals, in participant 02 Normal interference trial 01 segment 001 and participant 03 Soldier quiet trial 01 segment 001. Both CSI estimates were excluded from both errors and from the coverage denominator.

The fixed six-channel rule retained 345 of 383 development cases with MAE 0.50. A stricter eight-channel rule would have kept 326 with MAE 0.43. The reported analysis uses the original threshold to preserve coverage. The CSI estimator has no learned parameters.

## Supplementary leave-one-participant-out results

Each fold uses the same fixed algorithm and recalculates the constant from the other four people. These are descriptive checks because development waveforms informed the common reference procedure. The control for fold 05 includes participant 04, so its error differs from the primary comparison above. Each condition reports accepted / valid and the two MAEs in breaths/min.

| Held out | Trials | Valid / total | Quiet | CSI | Constant | Interference | CSI | Constant |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 01 | 20 | 158 / 158 | 67 / 74 | 0.38 | 2.88 | 70 / 84 | 0.53 | 2.99 |
| 02 | 22 | 150 / 151 | 83 / 87 | 0.35 | 3.48 | 52 / 63 | 0.65 | 3.42 |
| 03 | 18 | 75 / 76 | 35 / 35 | 0.38 | 2.41 | 38 / 40 | 0.87 | 1.95 |
| 04 | 9 | 25 / 25 | 15 / 19 | 1.43 | 7.24 | 5 / 6 | 6.06 | 7.21 |
| 05 | 16 | 57 / 57 | 24 / 24 | 0.49 | 2.47 | 31 / 33 | 1.77 | 2.05 |

## Reproduction and credit

Place the [v1.0.0 archive](https://github.com/Yunpeng-Ge/WiRe-Breath/releases/tag/v1.0.0) at `data/wire.zip` or use the project downloader. From the repository root run `python -m sensing.breath` and then `python -m pytest -q tests/test_breath.py`. The command also accepts `--archive PATH`. The pinned SHA-256 in [data.lock.json](../data.lock.json) is checked before processing. [web/breath.json](../web/breath.json) contains all 467 segment results, test plots, rejection reasons, grouped metrics and bootstrap intervals.

[WiRe-Breath](https://github.com/Yunpeng-Ge/WiRe-Breath) by Yunpeng Ge, He Wang and Ivan Wang-Hei Ho, [IEEE Journal of Biomedical and Health Informatics, 2025](https://doi.org/10.1109/JBHI.2025.3619664), is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The replay adapts the source recordings into filtered, normalized traces, spectra, derived frequencies and summary statistics. This project implements its own estimator.
