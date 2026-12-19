"""Waveform Mac receiver. Run python3 WaveformMac.py. Stop with Control-C."""

import ctypes as ct
import errno
import json
import re
import secrets
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

PAGE = None  # The standalone download embeds the local UI here.
PORT = 8765


def clean(rssi, noise):
    if not -125 <= rssi < 0:
        raise ValueError("Wi-Fi signal unavailable. Check that Wi-Fi is connected.")
    return {"rssi": rssi, "noise": noise if -125 <= noise < 0 else None}


class Receiver:
    """Use only the public CoreWLAN measurements on the default interface."""

    def __init__(self):
        if sys.platform != "darwin":
            raise RuntimeError(
                "This receiver needs macOS with an active Wi-Fi connection."
            )
        self.framework = ct.CDLL(
            "/System/Library/Frameworks/CoreWLAN.framework/CoreWLAN"
        )
        objc = ct.CDLL("/usr/lib/libobjc.A.dylib")
        self.objc = objc
        ptr = ct.c_void_p
        for name, result, args in [
            ("objc_getClass", ptr, [ct.c_char_p]),
            ("sel_registerName", ptr, [ct.c_char_p]),
            ("objc_autoreleasePoolPush", ptr, []),
            ("objc_autoreleasePoolPop", None, [ptr]),
        ]:
            fn = getattr(objc, name)
            fn.restype = result
            fn.argtypes = args
        self.client_class = objc.objc_getClass(b"CWWiFiClient")
        if not self.client_class:
            raise RuntimeError("macOS could not load CWWiFiClient.")
        # Use the correct return ABI for each no-argument Objective-C method.
        self.obj = ct.CFUNCTYPE(ptr, ptr, ptr)(("objc_msgSend", objc))
        self.integer = ct.CFUNCTYPE(ct.c_long, ptr, ptr)(("objc_msgSend", objc))
        self.selectors = {
            name: objc.sel_registerName(name.encode())
            for name in (
                "sharedWiFiClient",
                "interface",
                "rssiValue",
                "noiseMeasurement",
            )
        }

    def __call__(self):
        pool = self.objc.objc_autoreleasePoolPush()
        try:
            s = self.selectors
            client = self.obj(self.client_class, s["sharedWiFiClient"])
            interface = self.obj(client, s["interface"])
            if not interface:
                raise ValueError("No Wi-Fi interface. Enable Wi-Fi and join a network.")
            return clean(
                self.integer(interface, s["rssiValue"]),
                self.integer(interface, s["noiseMeasurement"]),
            )
        finally:
            self.objc.objc_autoreleasePoolPop(pool)


def make_handler(read, code, page):
    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def log_message(self, *args):
            pass

        def reply(
            self, status, data=None, content_type="application/json", origin=None
        ):
            payload = (
                b""
                if data is None
                else (
                    data if content_type.startswith("text") else json.dumps(data)
                ).encode()
            )
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Headers", "Authorization")
                self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
                self.send_header("Access-Control-Allow-Private-Network", "true")
                self.send_header("Vary", "Origin")
            self.end_headers()
            if payload:
                self.wfile.write(payload)

        def do_GET(self):
            host = "127.0.0.1:" + str(self.server.server_port)
            if self.headers.get("Host") != host:
                return self.reply(403)
            origin = self.headers.get("Origin")
            remote = origin and origin != "http://" + host
            if (
                remote
                and origin not in {"http://127.0.0.1:3000", "http://localhost:3000"}
                and not re.fullmatch(
                    r"https://[a-z0-9-]+--3000--preview\.chatgpt\.site", origin
                )
            ):
                return self.reply(403)
            if (
                self.path != "/"
                and not origin
                and self.headers.get("Sec-Fetch-Site") == "cross-site"
            ):
                return self.reply(403)
            if self.path == "/" and not remote:
                return self.reply(200, page, "text/html; charset=utf-8")
            if self.path != "/sample":
                return self.reply(404)
            if self.command == "OPTIONS":
                return self.reply(204, origin=origin)
            if remote and not secrets.compare_digest(
                self.headers.get("Authorization", "").encode(),
                b"Bearer " + code.encode(),
            ):
                return self.reply(
                    401,
                    {"error": "Incorrect pairing code. Check Terminal."},
                    origin=origin,
                )
            try:
                reading = read()
                self.reply(
                    200, dict(reading, time=round(time.time() * 1000)), origin=origin
                )
            except ValueError as error:
                self.reply(503, {"error": str(error)}, origin=origin)

        do_OPTIONS = do_GET

    return Handler


def open_server(handler, port=PORT):
    """Keep the default when available. Let the OS allocate the fallback atomically."""
    try:
        return HTTPServer(("127.0.0.1", port), handler)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        return HTTPServer(("127.0.0.1", 0), handler)


def pairing_code(port, code):
    return code if port == PORT else f"{port}-{code}"


def main():
    if PAGE is None:
        raise RuntimeError(
            "Run web/WaveformMac.py from the project or download the helper on the Live page."
        )
    receiver = Receiver()
    code = secrets.token_hex(6)
    with open_server(make_handler(receiver, code, PAGE)) as server:
        port = server.server_port
        if port != PORT:
            print(f"Port {PORT} is busy. Using port {port} for this session.")
        address = "http://127.0.0.1:" + str(port) + "/"
        print("Local dashboard", address)
        print(
            "Optional pairing code for the hosted Live page", pairing_code(port, code)
        )
        print(
            "Keep Terminal open. Press Control-C to stop. No readings are saved by the helper."
        )
        webbrowser.open(address)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Receiver stopped.")
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
