import argparse
import gzip
import hashlib
import http.client
import json
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path


ROOT = Path(__file__).resolve().parent
METRICS = ("server_cpu_ms", "peak_commit_mb", "requests", "bytes_out", "bytes_in", "sql_queries", "http_out")


class Cockpit:
    def __init__(self, client, deadline):
        self.client = client
        self.deadline = deadline

    def call(self, path, payload=None):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Délai du scénario dépassé.")
        self.client.timeout = remaining
        if self.client.sock:
            self.client.sock.settimeout(remaining)
        headers = {"Accept-Encoding": "gzip"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.client.request("GET" if body is None else "POST", path, body=body, headers=headers)
        response = self.client.getresponse()
        data = response.read()
        if response.getheader("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
        try:
            value = json.loads(data)
        except ValueError as exc:
            raise RuntimeError(f"{path} → HTTP {response.status} · réponse JSON attendue") from exc
        if not 200 <= response.status < 300:
            raise RuntimeError(f"{path} → HTTP {response.status} · {value}")
        return value


def visible_dashboard(value):
    return {**value, "history": value["history"][-24:]}


def exercise(cockpit):
    outputs = {"excursions": cockpit.call("/api/excursions"), "dashboards": [], "checklists": [], "reports": []}
    for phase in range(10):
        progressed = cockpit.call("/api/advance", {"minutes": 12})
        minute = (phase + 1) * 12
        if progressed["minute"] != minute:
            raise RuntimeError("Progression inattendue de l’horloge de mission.")
        view = visible_dashboard(cockpit.call("/api/dashboard"))
        for _ in range(3):
            if visible_dashboard(cockpit.call("/api/dashboard")) != view:
                raise RuntimeError("Le cockpit a changé pendant une minute de mission.")
        if view["time"]["minute"] != minute or view["hq"] != progressed["hq"]:
            raise RuntimeError("Le cockpit et l’acquisition sont désynchronisés.")
        if view["hq"]["received"] != (minute + 1) * len(view["sensors"]):
            raise RuntimeError("Certains relevés ne sont pas arrivés à Star Command.")
        outputs["dashboards"].append(view)

        if phase in (0, 2, 4, 6, 9):
            excursion = 2 if phase in (2, 9) else 1
            outputs["checklists"].append(cockpit.call(f"/api/checklist/{excursion}"))
        if phase in (3, 6, 9):
            outputs["reports"].append(cockpit.call("/api/report")["text"])
        if phase == 1:
            task = cockpit.call("/api/tasks", {"day": 2, "label": "Noter les traces près de la dune"})
        if phase == 6:
            cockpit.call(f"/api/tasks/{task['id']}", {"done": True})

    outputs["tasks"] = cockpit.call("/api/tasks")
    if not any(row["id"] == task["id"] and row["done"] for row in outputs["tasks"]):
        raise RuntimeError("La tâche terminée est absente du planning.")
    if {alert["kind"] for alert in view["alerts"]} != {"storm", "snake", "heat"}:
        raise RuntimeError("Les trois types d’alerte n’ont pas été exercés.")
    canonical = json.dumps(outputs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def wait_ready(process, marker, deadline):
    until = min(deadline, time.monotonic() + 10)
    while time.monotonic() < until:
        if process.poll() is not None:
            raise RuntimeError(f"Le cockpit s’est arrêté au démarrage (code {process.returncode}).")
        if marker.is_file():
            port = marker.read_text(encoding="ascii").strip()
            if port.isdecimal():
                return int(port)
        time.sleep(0.02)
    raise TimeoutError("Le cockpit n’a pas annoncé son port.")


def run(source):
    entry = source.resolve() / "app.py"
    if not entry.is_file():
        raise FileNotFoundError(entry)

    deadline = time.monotonic() + 50
    with tempfile.TemporaryDirectory(prefix="namib121-") as directory:
        directory = Path(directory)
        ready = directory / "ready"
        with (directory / "cockpit.log").open("w+b") as output:
            process = subprocess.Popen(
                [
                    sys.executable, "-B", "-X", "utf8", str(entry), "--port", "0", "--seed", "2019", "--manual-clock",
                    "--data-dir", str(directory / "data"), "--ready-file", str(ready),
                ],
                cwd=directory,
                stdout=output,
                stderr=subprocess.STDOUT,
            )
            try:
                port = wait_ready(process, ready, deadline)
                with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=5)) as client:
                    cockpit = Cockpit(client, deadline)
                    cockpit.call("/health")
                    cockpit.call("/__metrics/reset", {})
                    start = time.perf_counter()
                    cpu_start = time.process_time()
                    checksum = exercise(cockpit)
                    wall_ms = round((time.perf_counter() - start) * 1000, 3)
                    client_cpu_ms = round((time.process_time() - cpu_start) * 1000, 3)
                    measured = cockpit.call("/__metrics")
                    return {
                        "checksum": checksum,
                        "wall_ms": wall_ms,
                        "client_cpu_ms": client_cpu_ms,
                        **{key: measured[key] for key in METRICS},
                    }
            except Exception:
                output.seek(0)
                sys.stderr.write(output.read().decode("utf-8", errors="replace"))
                raise
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scénario de charge du cockpit Namib 121")
    parser.add_argument("--src", type=Path, default=ROOT / "src")
    args = parser.parse_args()
    print(json.dumps(run(args.src), separators=(",", ":")))
