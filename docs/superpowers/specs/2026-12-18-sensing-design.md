# Recorded Wi-Fi sensing in one day

Build and test in Cloud, version on GitHub and offer a personal browser link. A user can inspect whether motion in radio signals helps predict posture and 17 camera-space joints on held-out recordings. Keep respiration on an independent page using a separate source. No camera, live interception, identification, medical use, paid services or claims about new people in the pose set.

## Approaches

A local Streamlit server requires Python on the viewing computer. Serving Python inference in Cloud makes the browser depend on trained weights and data being online. I chose a portable static replay exported by the actual Python evaluation run. It gives instant seeking, predictable controls and an offline path, at the cost of limiting playback to published excerpts. A Cloud preview serves the app. Include the static assets on GitHub for portability.

## Delivery phases

1. Verify the pinned MIT 9-Action files and CC BY WiRe-Breath v1 archive. Audit times and quality. Group by recording before constructing causal one-second magnitude windows. Use the final four publisher test projects, the previous device pair for validation and earlier recordings for training. Reject missing or malformed examples and log support.
2. Compare stable posture models, controls and nine actions. Include majority, signal strength, missingness, logistic regression and forest. No label or timestamp features.
3. Compare mean, predicted template, ridge and a temporal CNN using masked joint targets. Measure PCK at 10% of visible reference diagonal, errors, per-action and mismatch controls. Report negative results, group variability and inspect mistakes.
4. Evaluate a fixed spectral breathing estimator with an independent waveform reference and a development median baseline. Reserve subject 05 for testing. Report rejection and error together.
5. Publish a replay with controls for playback, source, mismatched input and hidden reference, signal heatmap, posture and joint errors, a breathing explorer and evaluation report. Test replay and responsive behavior and push source, reproducible steps and compact results.

## Implementation choices

The builder owns sampling stride, model sizes, signal preprocessing, quality rules, seeds and visual layout. Document the frozen choices and limitations. Train with CPU and save weights locally, keeping raw data out of Git. Reference data can be revealed after inference and never sets predicted position. The demo makes no claim of live sensing or dense 3D recovery.
