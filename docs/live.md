# Live signal and movement experiment

## Setup and boundaries

Start [WaveformMac.py](../web/WaveformMac.py) on the Mac connected to Wi-Fi. The receiver calls Apple's [CWWiFiClient](https://developer.apple.com/documentation/corewlan/cwwificlient) and [CWInterface](https://developer.apple.com/documentation/corewlan/cwinterface) through the Objective-C runtime. It requests RSSI and noise on the current interface. The helper does not scan for other networks, collect identifiers, access the camera or read network traffic.

The dashboard requests one sample about every 500 ms. These are poll timestamps. The radio and macOS control how often the underlying measurements change. A flat line can mean cached readings. Noise can be unavailable. The local helper binds exclusively to 127.0.0.1 on port 8765 when available. If it is in use, macOS assigns a free port. The browser requests data directly from the helper. No receiver data or pairing code goes to the Cloud server. Up to one hour is retained in tab memory. CSV export is manual. Disconnect stops that tab's requests. Control-C stops the helper.

The local dashboard starts automatically. On a paired Cloud preview, only enter the code in your own Waveform tab. The helper checks the requested host, restricts origins and requires a per-run random code for cross-origin reads. The code is sent in the authorization header and discarded on disconnect. If the browser disallows requests to the Mac from HTTPS, use the local page directly. No security settings need to be disabled.

## Room map

Choose **Edit zones**. Assign two or three names and grid positions, for example Desk on the left and Door on the right. The names and placement describe your layout. The map has no automatic geometry or scale. **Learn zones** marks each destination in amber. You have five seconds to reach it, then ten seconds to stand still. Two spots take about one minute and three take about 90 seconds. Keep the browser tab visible. The first visit sets each reference and the second checks it. After a successful check, a ten-second wait prevents the last training samples from being presented as a live match.

The map compares the median signal strength in dBm over each ten-second window, using only readings from the fixed receiver. It requires the same sampling quality as the movement experiment. Flat windows and windows with standard deviation above 2.5 dB are rejected. Two reference medians must differ by at least 4 dB and twice the sum of their standard deviations. A live median must be within the larger of 1.5 dB and the reference deviation of the closest reference, and at least 2 dB closer to that reference than the runner-up. Live variation must stay within 1 dB above the reference deviation. Every second visit must match the correct reference. These are conservative experimental rules without measured accuracy on your network.

A mint symbol marks a possible match. With no clear match or with walking-like variation, the map clears the marker. The separate activity icon reflects the movement calibration. **Unknown** is expected when the signal cannot distinguish the locations. There is no empty-room class. A matching reading can occur even in an empty room. Never use this to decide whether someone is present. An ordinary single radio link cannot determine continuous position, orientation or detailed activities. Only use this experiment in your own space with consent.

**Clear** removes the zone references. Editing zones, reloading or disconnecting also invalidates them. Recalibrate after changing network or moving the Mac or router. Zone names, layout and calibration stay in memory. The CSV contains only timestamps and radio measurements.

## Movement calibration

A three-second countdown precedes each ten-second trial. Keep the tab visible. The experiment measures the population standard deviation of signal strength in dB. Each trial requires at least 14 samples spanning 8.5 seconds with no interval exceeding 1.5 seconds. The first walking trial must exceed the first still trial by at least 0.75 dB. The midpoint sets a threshold. A second still trial must fall strictly below it and a second walking trial strictly above it.

After a successful check the dashboard compares each rolling ten-second window against that threshold. Unchanged readings and insufficient data have separate states. These thresholds are experimental settings, with no population accuracy claim. A passing pair demonstrates a local difference during the test. It cannot identify its cause. Test again after any change in placement or network. Use only in a private space with consent.

## Troubleshooting and checks

- If Python is missing, install [Python for macOS](https://www.python.org/downloads/macos/). The Live page downloads WaveformMac-v3.py. Use the actual file name and folder in Terminal if your browser renamed it.
- If an older download reports “Address already in use”, try [the default local address](http://127.0.0.1:8765/). If it does not show Waveform, download the latest helper and start it once. The updated helper leaves existing listeners alone. Use the local address printed in Terminal and copy the entire pairing code, including any port prefix, into a refreshed Live tab.
- If the receiver reports missing signal, check Wi-Fi association and reconnect. If variation is inconclusive, try a different position, then repeat with the Mac stationary.
- To rebuild the download from [receiver.py](../mac/receiver.py) and the [live view](../web/live.html), run `make mac-helper`. Run `python -m pytest -q` and `node tests/live.cjs` and `node tests/room.cjs` for measurement, authorization and calibration checks. With `make serve` running, use `PYTHONPATH=. python tests/live_browser.py` in the Linux test environment with Playwright and Chromium. Run `python tests/room_browser.py` to exercise both calibrations with time-compressed synthetic samples. The receiver browser test uses controlled inputs on a real loopback server and checks pairing, lost readings, CSV export and trial controls.
- Physical verification requires a Mac. Compare the signal to the RSSI reported by macOS, check the graph and timestamps for at least a minute, complete calibration, export CSV and verify disconnect clears the measurements. The Linux Cloud tests cannot validate the native radio call.
