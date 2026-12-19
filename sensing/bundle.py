"""Package the static app as one offline HTML file."""

import json
from pathlib import Path


def build(root):
    html = (root / "index.html").read_text()
    css = (root / "style.css").read_text()
    js = (root / "app.js").read_text()
    data = {
        key: json.loads((root / f"{key}.json").read_text())
        for key in ["replay", "results", "breath"]
    }
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    assert "const cache = {};" in js
    js = js.replace("const cache = {};", "const cache = " + payload + ";")
    html = html.replace(
        '<link rel="stylesheet" href="style.css">', "<style>" + css + "</style>"
    )
    html = html.replace('<script src="app.js" defer></script>', "")
    html = html.replace('href="live.html"', 'href="https://github.com/imayankss/Wi-Fi-based-Human-Sensing-#start-live-sensing-on-a-mac"')
    return html.replace("</body>", "<script>" + js + "</script></body>")


if __name__ == "__main__":
    Path("Waveform.html").write_text(build(Path("web")))
