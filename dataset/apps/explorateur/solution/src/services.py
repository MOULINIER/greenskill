import hashlib
import json
import socket
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock, Thread
from urllib.parse import parse_qs, urlsplit

from model import SENSOR_ORDER, forecast


class RequestError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class JsonHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    metrics = None
    body_size = 0

    def setup(self):
        super().setup()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.connection.settimeout(30)

    def log_message(self, format, *args):
        pass

    def payload(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise RequestError(400, "Longueur de requête invalide.") from exc
        if not 0 < length <= 256 * 1024:
            self.close_connection = True
            raise RequestError(400, "Taille de requête invalide.")
        data = self.rfile.read(length)
        self.body_size = len(data)
        try:
            value = json.loads(data)
        except (UnicodeDecodeError, ValueError) as exc:
            raise RequestError(400, "Document JSON invalide.") from exc
        if not isinstance(value, dict):
            raise RequestError(400, "Objet JSON attendu.")
        return value

    def respond(self, value, status=200):
        self.send_body(status, json_bytes(value), "application/json; charset=utf-8")

    def send_body(self, status, body, content_type, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        if self.metrics is not None and not self.path.startswith("/__metrics"):
            self.metrics.response(self.body_size, len(body))
        self.end_headers()
        self.wfile.write(body)


class WeatherHandler(JsonHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/status":
            with self.server.state["lock"]:
                calls = self.server.state["calls"]
            self.respond({"calls": calls})
            return
        if url.path != "/forecast":
            self.respond({"error": "Service météo inconnu."}, 404)
            return
        try:
            hour = int(parse_qs(url.query).get("hour", [""])[0])
        except ValueError:
            self.respond({"error": "Heure de mission invalide."}, 400)
            return
        with self.server.state["lock"]:
            self.server.state["calls"] += 1
        time.sleep(0.004)
        self.respond(forecast(hour))


def receipt(state):
    return {
        "received": state["received"],
        "last_minute": state["last"][0],
        "digest": state["digest"].hexdigest(),
    }


class HeadquartersHandler(JsonHandler):
    def do_GET(self):
        if self.path != "/status":
            self.respond({"error": "Service Star Command inconnu."}, 404)
            return
        state = self.server.state
        with state["lock"]:
            status = {**receipt(state), "calls": state["calls"]}
        self.respond(status)

    def do_POST(self):
        if self.path != "/vigilance":
            self.close_connection = True
            self.respond({"error": "Service Star Command inconnu."}, 404)
            return
        self.body_size = 0
        try:
            samples = self.payload()["samples"]
            if not isinstance(samples, list) or not samples:
                raise ValueError
            records = [
                (int(row["minute"]), SENSOR_ORDER[row["sensor"]], int(row["value"]))
                for row in samples
            ]
        except (RequestError, KeyError, TypeError, ValueError):
            self.respond({"error": "Relevé de vigilance invalide."}, 400)
            return

        time.sleep(0.001)
        state = self.server.state
        with state["lock"]:
            state["calls"] += 1
            for minute, sensor, value in records:
                key = (minute, sensor)
                if key > state["last"]:
                    state["last"] = key
                    state["received"] += 1
                    state["digest"].update(f"{minute},{sensor},{value}\n".encode("ascii"))
            status = receipt(state)
        self.respond(status)


@contextmanager
def local_service(handler):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.state = {
        "lock": Lock(), "calls": 0, "received": 0, "last": (-1, -1), "digest": hashlib.sha256(),
    }
    worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    worker.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        worker.join()
