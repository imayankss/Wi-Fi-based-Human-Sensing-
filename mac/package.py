"""Build a self-contained helper from local sources. No network or external packages."""

from pathlib import Path


def package():
    web = Path("web")
    html = (web / "live.html").read_text()
    html = html.replace(
        '<link rel="stylesheet" href="style.css">',
        "<style>" + (web / "style.css").read_text() + "</style>",
    )
    html = html.replace(
        '<link rel="stylesheet" href="room.css">',
        "<style>" + (web / "room.css").read_text() + "</style>",
    )
    for js in ["motion.js", "zones.js", "room.js", "live.js"]:
        html = html.replace(
            f'<script src="{js}"></script>',
            "<script>" + (web / js).read_text() + "</script>",
        )
    html = html.replace("<body>", "<body data-receiver>")
    html = html.replace('href="live.html"', 'href="/"')
    html = html[: html.index('<a href="index.html#')] + html[html.index("</nav>") :]
    code = Path("mac/receiver.py").read_text()
    assert "PAGE = None" in code
    return code.replace("PAGE = None", "PAGE = " + repr(html), 1)


if __name__ == "__main__":
    Path("web/WaveformMac.py").write_text(package())
