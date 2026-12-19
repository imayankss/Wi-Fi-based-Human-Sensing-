# Waveform · Wi-Fi human sensing

Use **Live** to compare the Wi-Fi signal with two or three spots in your room and see a still-like or walking-like activity icon. Use **Replay** to explore seven excerpts from real Wi-Fi recordings. Watch the radio heatmap, inspect nine posture and motion probabilities, and compare two 17-joint estimates with the recorded camera keypoints. A separate experiment estimates breathing rate from 30-second segments.

![Waveform showing a recorded standing-to-sitting transition, predicted joints and channel amplitudes](docs/replay.png)

## Start live sensing on a Mac

1. Join your Wi-Fi network. In **Live**, choose **Download Mac helper** or save the [single Python file](https://github.com/imayankss/Wi-Fi-based-Human-Sensing-/raw/refs/heads/main/web/WaveformMac.py) as `WaveformMac-v3.py` in Downloads.
2. Run `python3 ~/Downloads/WaveformMac-v3.py` in Terminal. The helper needs Python 3.9 or newer with its standard library. No pip install or cloud login is needed for the local dashboard.
3. The local dashboard opens automatically. If port 8765 is busy, the helper chooses a free port. Use the address shown in Terminal. Keep Terminal open and start calibration. If you also want the hosted page to show the readings, enter the entire Terminal pairing code, including any port prefix, in **Live** on the same Mac. Allow local network access if requested. Keep the code private.
4. Keep the Mac and router fixed. Open **Edit zones**, name two spots such as Desk and Door, and place them on the schematic. Choose **Learn zones** and follow the prompts for two visits per spot. Wait ten more seconds after the check. If the signal is ambiguous, the map says **Unknown**.
5. Click **Set up movement**, then **Start calibration**. Stay still, walk across the Wi-Fi path, then repeat both. A failed check disables the estimate. Save CSV before reconnecting or closing the page. Press Control-C in Terminal to shut down the receiver.

The map is a comparison of signal patterns. It cannot locate a person precisely or identify specific activities. The two experiments may fail independently. The room view also works with an existing v2 receiver paired to an updated hosted Live tab. The v3 download includes the room view locally.

The live signal, noise when available, signal-to-noise ratio and variation come from macOS CoreWLAN. A single signal-strength reading cannot supply the subcarriers the pose model needs. The movement experiment is sensitive to interference and cached readings. See [live setup, safeguards and testing](docs/live.md).

## Open the recorded dashboard

The [web directory](web) contains the complete app and precomputed results. It needs no camera, user account, dataset download or ML runtime. From a checkout with Python 3 installed, run the following commands.

```sh
python3 -m sensing.bundle
```

Open **Waveform.html** in your browser. You can copy that single file to another computer. To serve the app locally instead, run `python3 -m http.server 3000 --bind 127.0.0.1 --directory web` and visit [localhost:3000](http://localhost:3000).

1. In **Replay**, choose Recording 01 · Clip 1. It opens paused 2.4 seconds in. Drag the scrubber to zero to see the lead-in, then play through the transition.
2. Use **Reveal reference** to inspect the wrist and knee errors. **Class template** draws the mean training skeleton for the predicted action. **Temporal CNN** predicts coordinates directly. Both use radio input only.
3. Turn on **Mismatch**. The input comes from a different action and time in the same recording. The comparison target stays fixed. A similar prediction suggests the model relies on a typical pose.
4. **Evaluation** shows the held-out results and failures. **Breathing** uses a different dataset and includes rejected examples.

Replay and Breathing use recorded channel state information (CSI). The live experiment cannot establish that a person is present, recover a pose or provide medical measurements.

## What worked

The posture classifier learned some action information. Precise joint tracking remained unreliable. The breathing experiment was strongest in quiet conditions.

| Test | Result | Comparison |
|---|---:|---|
| Stable standing, sitting and lying | 0.361 macro-F1 for CSI logistic regression | 0.153 majority and **0.428 RSSI only** |
| Nine actions including transitions | 0.205 macro-F1, 25.5% accuracy | 0.104 macro-F1 for mismatched input and 0.029 majority |
| Predicted class template | **17.0%** of visible joints within tolerance | Median error 141 px |
| Temporal CNN | 6.3% within tolerance | 5.3% mismatched, 5.9% shuffled within action |
| Breathing, participant 05 | **1.21 breaths/min** mean absolute error | 2.16 for a fixed guess on the same 55 of 57 segments |

Joint tolerance is 10% of the reference skeleton's visible bounding-box diagonal. The four test recordings used the same device pair. The dataset cannot establish generalization to unseen people or rooms. See the [pose analysis](docs/pose.md), [breathing analysis](docs/breath.md), [validation report](web/validation.json) and [test report](web/results.json).

## Run the trained models

The repository includes a compact [model archive](models/waveform.npz) and an [example](models/example.npz) with the expected predictions. Python 3.12 was used on Linux CPU.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
# Linux CPU only. On a Mac skip this line and use the requirements below.
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python -m sensing.infer
python -m pytest -q
```

The inference command writes `predictions.npz` with nine probabilities, CNN coordinates and a template per window. For compatible measurements use `python -m sensing.infer my.npz --output output.npz`. The sole input key is `x`, a float array shaped [windows, 8, 64] containing ordered one-second windows of ESP32-C6 HT20 magnitude medians. Use the timestamp and quality checks in [sensing/data.py](sensing/data.py) before supplying arrays. Aggregate signal strength alone cannot provide this input.

## Reproduce the five recorded-data phases

Run `make reproduce` from the activated environment with curl and Make installed. Allow several GB of disk space. This downloads about 1.25 GB of source data, verifies checksums, rebuilds the models and reports, runs the tests and packages the app. The commands below also work individually in order.

| Phase | Command | Output |
|---|---|---|
| 1 · Verify and align | `python -m sensing.fetch` then `python -m sensing.data` | [Pinned sources](data.lock.json), [split and coverage audit](web/audit.json), local windows |
| 2 · Classify | `python -m sensing.posture` | Baseline comparisons and validation-selected classifier |
| 3 · Estimate joints | `python -m sensing.train_pose` then `python -m sensing.run` | Three CNN seeds, baselines, controls, weights and replay |
| 4 · Estimate breathing | `python -m sensing.breath` | [WiRe-Breath report and test signals](web/breath.json) |
| 5 · Test and package | `python -m pytest -q` then `python -m sensing.bundle` | Standalone browser app |

To omit breathing data during pose-only development, use `python -m sensing.fetch --pose-only`. Raw inputs stay under `data/`. Training caches, checkpoints and per-window predictions stay under `runs/`. Only load local joblib checkpoints you generated yourself. The released NPZ model loads with pickle disabled.

For browser tests install Playwright and set `CHROMIUM` to a Chromium executable. Run `python tests/browser.py http://127.0.0.1:3000` with the server running, then `python tests/offline.py` after bundling.

## Data and credit

- [WiFi CSI 9-Action Pose](https://huggingface.co/datasets/atanasuke/wifi-csi-9action-pose) by atanasuke, [MIT](docs/pose-data-license.md). The replay includes processed CSI, camera-derived keypoints and predicted coordinates. The reference keypoints can contain errors.
- [WiRe-Breath v1.0.0](https://github.com/Yunpeng-Ge/WiRe-Breath/releases/tag/v1.0.0) by Yunpeng Ge, He Wang and Ivan Wang-Hei Ho, [2025 paper](https://doi.org/10.1109/JBHI.2025.3619664), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Adapted into normalized traces, spectra, rates and statistics.

The models, evaluation code and interface were developed for this project.
