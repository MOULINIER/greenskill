import argparse
import gzip
import hashlib
import http.client
import logging
import re
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread
from urllib.parse import urlsplit

from instrumentation import Metrics
from mission import Mission
from model import MISSION_MINUTES
from services import HeadquartersHandler, JsonHandler, RequestError, WeatherHandler, local_service


STATIC = Path(__file__).parent / "static"
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/dashboard.css": ("dashboard.css", "text/css; charset=utf-8"),
    "/dashboard.js": ("dashboard.js", "text/javascript; charset=utf-8"),
}
CHECKLIST = re.compile(r"/api/checklist/([1-9][0-9]{0,8})")
TASK = re.compile(r"/api/tasks/([1-9][0-9]{0,8})")


def accepts_gzip(header):
    encodings = {}
    for entry in header.lower().split(","):
        coding, *options = entry.strip().split(";")
        quality = 1.0
        for option in options:
            name, _, value = option.strip().partition("=")
            if name == "q":
                try:
                    quality = float(value)
                except ValueError:
                    quality = 0.0
        encodings[coding.strip()] = quality
    return 0 < encodings.get("gzip", encodings.get("*", 0)) <= 1


def load_assets():
    assets = {}
    for path, (filename, content_type) in ASSETS.items():
        body = (STATIC / filename).read_bytes()
        etag = 'W/"' + hashlib.sha256(body).hexdigest() + '"'
        assets[path] = (body, content_type, etag)
    return assets


class CockpitHandler(JsonHandler):
    @property
    def metrics(self):
        return self.server.metrics

    @property
    def mission(self):
        return self.server.mission

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def dispatch(self, method):
        self.body_size = 0
        path = urlsplit(self.path).path
        try:
            if method == "GET" and path in ASSETS:
                self.asset(path)
                return
            if method == "GET" and path == "/health":
                self.respond({"ready": True})
                return
            if method == "GET" and path == "/__metrics":
                self.respond(self.metrics.snapshot())
                return
            if method == "POST" and path == "/__metrics/reset":
                if self.headers.get("Content-Length", "0") != "0":
                    self.payload()
                self.metrics.reset()
                self.respond({"ok": True})
                return

            payload = self.payload() if method == "POST" else {}
            with self.mission.lock:
                status, result = self.route(method, path, payload)
            self.respond(result, status)
        except RequestError as exc:
            self.respond({"error": str(exc)}, exc.status)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except (OSError, http.client.HTTPException):
            logging.exception("Service de mission interrompu")
            self.respond({"error": "Service de mission interrompu."}, 502)

    def asset(self, path):
        body, content_type, etag = self.server.assets[path]
        headers = {"ETag": etag, "Cache-Control": "no-cache" if path == "/" else "max-age=300"}
        supplied_tags = {tag.strip().removeprefix("W/") for tag in self.headers.get("If-None-Match", "").split(",")}
        if "*" in supplied_tags or etag.removeprefix("W/") in supplied_tags:
            self.send_body(304, b"", content_type, headers)
            return
        self.send_body(200, body, content_type, headers)

    def send_body(self, status, body, content_type, headers=None):
        headers = dict(headers or {})
        headers.setdefault("Cache-Control", "no-store")
        if len(body) >= 512 or status == 304:
            headers["Vary"] = "Accept-Encoding"
        if len(body) >= 512 and accepts_gzip(self.headers.get("Accept-Encoding", "")):
            body = gzip.compress(body, compresslevel=4, mtime=0)
            headers["Content-Encoding"] = "gzip"
        super().send_body(status, body, content_type, headers)

    def route(self, method, path, payload):
        if method == "GET":
            return self.get_data(path)
        if path == "/api/advance" and self.server.manual_clock:
            count = payload.get("minutes")
            if type(count) is not int or not 1 <= count <= 120:
                raise RequestError(400, "Choisir entre 1 et 120 minutes.")
            return 200, self.mission.advance(count)
        if path == "/api/tasks":
            day, label = payload.get("day"), payload.get("label")
            if type(day) is not int or not 1 <= day <= 121:
                raise RequestError(400, "Jour de mission invalide.")
            if not isinstance(label, str) or not label.strip() or len(label) > 120:
                raise RequestError(400, "Libellé attendu (120 caractères maximum).")
            return 201, self.mission.store.add_task(day, label.strip())
        task = TASK.fullmatch(path)
        if task:
            done = payload.get("done")
            if type(done) is not bool:
                raise RequestError(400, "État de tâche invalide.")
            if self.mission.store.set_task(int(task[1]), done):
                return 200, {"done": done}
        raise RequestError(404, "Ressource de mission inconnue.")

    def get_data(self, path):
        if path == "/api/dashboard":
            return 200, self.mission.dashboard()
        if path == "/api/report":
            return 200, self.mission.report()
        if path == "/api/tasks":
            return 200, self.mission.store.tasks()
        if path == "/api/excursions":
            return 200, self.mission.store.excursions()
        checklist = CHECKLIST.fullmatch(path)
        if checklist:
            data = self.mission.store.checklist(int(checklist[1]))
            if data is not None:
                return 200, data
        raise RequestError(404, "Ressource de mission inconnue.")


def run_clock(mission, interval, stop):
    while not stop.wait(interval):
        if mission.minute + 1 >= MISSION_MINUTES:
            return
        try:
            mission.advance(1)
        except (OSError, http.client.HTTPException, RequestError):
            logging.exception("Acquisition interrompue")


def main():
    parser = argparse.ArgumentParser(description="Cockpit de l’explorateur · Namib 121")
    parser.add_argument("--port", type=int, default=8102)
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    parser.add_argument("--seed", type=int, default=2019)
    parser.add_argument("--interval", type=float, default=60, help="Secondes réelles par minute de mission")
    parser.add_argument("--manual-clock", action="store_true")
    parser.add_argument("--ready-file", type=Path)
    args = parser.parse_args()
    if not 0 <= args.port <= 65535 or not 0 < args.interval < float("inf"):
        parser.error("Le port ou l’intervalle est invalide.")
    args.data_dir.mkdir(parents=True, exist_ok=True)

    with local_service(WeatherHandler) as weather, local_service(HeadquartersHandler) as hq:
        with ThreadingHTTPServer(("127.0.0.1", args.port), CockpitHandler) as server:
            server.metrics = Metrics()
            server.assets = load_assets()
            server.manual_clock = args.manual_clock
            server.mission = Mission(args.data_dir, server.metrics, weather, hq, args.seed)
            stop = Event()
            worker = Thread(target=run_clock, args=(server.mission, args.interval, stop), daemon=True)
            if not args.manual_clock:
                worker.start()
            try:
                if args.ready_file:
                    args.ready_file.write_text(str(server.server_port), encoding="ascii")
                print(f"Cockpit : http://127.0.0.1:{server.server_port} | météo : {weather} | Star Command : {hq}", flush=True)
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                stop.set()
                if worker.is_alive():
                    worker.join()
                with server.mission.lock:
                    server.mission.close()


if __name__ == "__main__":
    main()
