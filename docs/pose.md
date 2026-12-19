# How much movement did the model recover?

The class template was the strongest joint baseline, both during validation (16.8% PCK) and on the four final recordings (17.0%). The direct temporal model was close to its own shuffled-input controls. A moving skeleton in the replay is weak evidence of precise motion tracking.

## Data and measurement

The [source](https://huggingface.co/datasets/atanasuke/wifi-csi-9action-pose) provides a single published split. Use its project manifest to pair CSI and frame files. Keep all data from each project together, including both simultaneously recorded devices. For inference, consistently select the lexicographically first receiver per project. Use the seven projects containing REMOTE_148 for validation and the four marked test_data for final testing. The [audit](../web/audit.json) identifies each split and device. Their recording dates and device sets are disjoint across splits. Some training projects share portions of the same day. No subject or room identifiers support a claim about new people or rooms.

| Partition | Projects | Accepted / candidate windows |
|---|---:|---:|
| Train | 21 | 41,178 / 43,041 |
| Validation | 7 | 13,111 / 13,310 |
| Test | 4 | 7,280 / 8,089 |

The pipeline saw 2,176,750 packets from the selected receivers and 377,040 camera frames. It excluded 54,887 frames outside the keep range or with unknown labels before supervised scoring. At the fixed stride of five frames, a candidate is a retained endpoint. Playback recomputes selected intervals at the full 15 fps. The replay covers seven excerpts and 872 frames. Its examples are illustrative. All metrics use the fixed evaluation stride.

Use PC and camera epoch milliseconds as provided, with no estimated clock offset. Timing uncertainty remains. In training, the median absolute change between time bins, averaged over channels and bin pairs per window, was 0.35 for stable examples and 2.34 for the remaining examples. This sanity check does not certify frame-level synchronization. Equal packet timestamps occur in bursts. Keep distinct packets sharing a timestamp and use median aggregation. No malformed CSI rows were found for the selected receivers.

Each prediction uses (t − 1000 ms, t]. Eight 125 ms bins cover the history. On the first training project, 32 bins yielded only 3 valid windows out of 1,532 because reception was bursty. Eight bins yielded 1,327. Reject cuts, sequence resets, packet gaps above 200 ms including edges, and more than one empty bin. Impute remaining empty bins using training medians. Fit the active-channel mask, means and standard deviations on training alone. The CNN input has 56 magnitude channels and one missingness flag. The display clips magnitudes to ±2.5 training standard deviations. Reference labels, coordinates and timestamps are excluded from the model input.

## Selection and controls

Stable windows must have a full second of continuous frame history with the same stable label throughout. All nine-action examples use the endpoint label. The classifier sees channel means, standard deviations and mean absolute differences. Fit balanced logistic regression and a 48-tree, depth-12 random forest, alongside majority, signal strength and missingness controls. The nine-action validation macro-F1 was 0.153 for CSI logistic regression and 0.128 for the forest. The selected logistic model feeds the template. Its scores are uncalibrated.

| Stable test model | Macro-F1 |
|---|---:|
| Majority | 0.153 |
| Missingness | 0.163 |
| RSSI only | 0.428 |
| CSI logistic | 0.361 |
| CSI forest | 0.366 |

Only 2,205 accepted test windows met the stable criterion. Signal strength alone was competitive. Across all nine actions, RSSI achieved 0.199 macro-F1 and 28.3% accuracy. CSI logistic regression achieved 0.205 and 25.5%. There is little support for a general advantage from CSI over RSSI on this split.

The target is a COCO-17 skeleton in camera pixels. Ignore invalid coordinates and keypoint confidence below 0.3. Compute the mean over visible training coordinates, a per-action template selected by the radio classifier, and ridge regression per joint. The CNN has 32- and 64-channel width-three convolutions followed by a 128-unit hidden layer and 34 coordinates. Train with masked Smooth L1 loss, training-only target normalization and AdamW at 0.001. Batch size 256 suits the Cloud CPU. Stop after three validation epochs without improvement, with a 12-epoch cap. A 16-window sanity run reduced the loss from 0.529 to 0.00050. Seeds 42, 43 and 44 scored 6.28%, 6.74% and 6.09% test PCK. The replay uses the preselected first seed.

For PCK@0.10, pool visible joints within 10% of the diagonal of each frame's visible reference bounding box. Ignore frames with fewer than six visible joints or a zero diagonal. All 7,280 windows contributed, totaling 99,780 visible joints. See [results](../web/results.json) for per-action, per-joint and transition slices.

| Joint estimator | PCK | Median error (px) | Transition PCK |
|---|---:|---:|---:|
| Training mean | 4.2% | 157.9 | 5.0% |
| Predicted class template | 17.0% | 141.0 | 12.1% |
| Ridge | 5.2% | 154.6 | 6.5% |
| Temporal CNN | 6.3% | 145.7 | 6.3% |
| CNN with different action | 5.3% | 156.0 | 6.7% |
| CNN shuffled within action | 5.9% | 150.1 | 5.9% |

Mismatching selects another action in the same recording with replacement. Within-action shuffling rotates a randomized list within each action and recording. These controls reindex predictions from the same fixed inference function. Both changed the donor index on every test window. Some nearby windows may share packets within a split. The interactive mismatch separately requires a time difference over one second. Labels determine control assignments and example selection only.

With just four test projects the uncertainty is substantial. A 2,000-draw whole-project bootstrap gave descriptive 95% intervals of 0.138–0.230 for nine-action macro-F1, 18.9–29.4% for accuracy and 2.4–10.5% for CNN PCK. The score always includes all nine labels. Individual recordings may lack some labels. Per-recording CNN PCK was 12.7%, 9.6%, 1.6% and 3.8%. Overlapping frames are not independent experiments. Camera-derived reference errors also affect the scores.
