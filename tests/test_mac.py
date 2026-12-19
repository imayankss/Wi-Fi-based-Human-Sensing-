import http.client
import json
import threading
from http.server import HTTPServer

import pytest

from mac.receiver import Receiver, clean, make_handler


def test_measurements():
    assert clean(-63, -92) == {"rssi": -63, "noise": -92}
    assert clean(-60, 0) == {"rssi": -60, "noise": None}
    with pytest.raises(ValueError):
        clean(0, -99)


@pytest.fixture
def server():
    srv = HTTPServer(
        ("127.0.0.1", 0),
        make_handler(lambda: clean(-65, -90), "sample-code", "<main>Receiver</main>"),
    )
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()
    thread.join()


def get(server, method="GET", path="/sample", **headers):
    c = http.client.HTTPConnection(*server.server_address, timeout=3)
    c.request(method, path, headers=headers)
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()


def test_local(server):
    assert b"Receiver" in get(server, path="/")[2]
    status, headers, body = get(server)
    assert status == 200 and headers["Cache-Control"] == "no-store"
    assert json.loads(body)["rssi"] == -65
    assert get(server, Host="invalid.example")[0] == 403
    assert get(server, Origin="https://invalid.example")[0] == 403
    assert get(server, path="/anything")[0] == 404


def test_remote_requires_pairing(server):
    origin = "https://example--3000--preview.chatgpt.site"
    assert get(server, Origin=origin)[0] == 401
    assert get(server, Origin=origin, Authorization="Bearer invalid")[0] == 401
    status, headers, _ = get(server, "OPTIONS", Origin=origin)
    assert status == 204 and headers["Access-Control-Allow-Origin"] == origin
    assert get(server, Origin=origin, Authorization="Bearer sample-code")[0] == 200
    assert (
        get(server, Origin=origin + ".evil.net", Authorization="Bearer sample-code")[0]
        == 403
    )


def test_platform():
    import sys

    if sys.platform != "darwin":
        with pytest.raises(RuntimeError, match="macOS"):
            Receiver()


def test_local_fallback_link(server):
    assert get(server, path="/", **{"Sec-Fetch-Site": "cross-site"})[0] == 200
    assert get(server, path="/sample", **{"Sec-Fetch-Site": "cross-site"})[0] == 403


def test_download_current():
    from pathlib import Path

    from mac.package import package

    assert Path("web/WaveformMac.py").read_text() == package()


def test_busy_port_keeps_existing_listener(server):
    from mac.receiver import open_server

    handler = make_handler(lambda: clean(-71, -91), "new", "Second dashboard")
    with open_server(handler, server.server_port) as other:
        assert other.server_port != server.server_port
        assert other.server_address[0] == "127.0.0.1"
        assert json.loads(get(server)[2])["rssi"] == -65
