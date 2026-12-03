#!/usr/bin/env python3
"""Exécute le parcours SurfTrack sur une base SQLite temporaire."""

import argparse
import csv
import gzip
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time


ROOT = Path(__file__).resolve().parent
IMPORT_HEADER = "spot_code,surfer_id,date,start,end,bathers,practitioners,fishing,leisure,sail,products,sightings"
JOURNAL_FIELDS = ("id", "spotId", "waterman", "date", "start", "end", "durationMinutes")
PAGE_SIZE = 24


class SurfClient:
    def __init__(self, port, deadline):
        self.connection = http.client.HTTPConnection("127.0.0.1", port)
        self.deadline = deadline
        self.requests = self.bytes_in = self.bytes_out = 0

    def call(self, path, *, method="GET", body=None, content_type=None, status=200, measured=True):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Temps maximal du scénario dépassé.")
        self.connection.timeout = remaining
        if self.connection.sock is not None:
            self.connection.sock.settimeout(remaining)
        headers = {"Accept-Encoding": "gzip"}
        if content_type:
            headers["Content-Type"] = content_type
        self.connection.request(method, path, body=body, headers=headers)
        with self.connection.getresponse() as response:
            data = response.read()
            if response.status != status:
                raise RuntimeError(f"{method} {path}: HTTP {response.status}, attendu {status}: {data[:300]!r}")
            if measured:
                self.requests += 1
                self.bytes_in += len(body or b"")
                self.bytes_out += len(data)
            if response.getheader("Content-Encoding") == "gzip":
                data = gzip.decompress(data)
        return data

    def json(self, path, *, payload=None, status=200):
        if payload is None:
            return json.loads(self.call(path, status=status))
        return json.loads(self.call(path, method="POST", body=json.dumps(payload).encode(),
                                    content_type="application/json", status=status))


def import_body():
    rows = [IMPORT_HEADER]
    rejected = []
    for index in range(1200):
        fields = [f"FR{index % 40 + 1:03}", str(index % 300 + 1), "2026-12-03", "10:00", "11:15",
                  "9", "2", "0", "1", "0", "sunscreen|fuel", "plastic"]
        if index % 30:
            rejected.append(index + 2)
            match index % 10:
                case 1:
                    fields[0] = "XX004"
                case 2:
                    fields[0] = "FR999"
                case 3:
                    fields[5] = "-1"
                case 4:
                    fields[1] = "999999999999999999"
                case 5:
                    fields[3] = "32:00"
                case 6:
                    fields[11] = "unknown"
                case _:
                    fields[5] = "inconnu"
        rows.append(",".join(fields))
    return ("\n".join(rows) + "\n").encode(), {"imported": 40, "rejected": rejected}


def export_rows(payload):
    rows = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""))
    header = next(rows)
    return header, sorted(rows, key=lambda row: int(row[0]))


def workload(client):
    catalog = client.json("/api/spots")
    surfers = client.json("/api/surfers")
    if len(catalog) != 40 or len(surfers) != 300:
        raise RuntimeError("Le catalogue de démonstration est incomplet.")

    created = []
    for index in range(30):
        draft = {
            "spotId": index % 10 + 1, "surferId": index + 1, "date": "2026-12-03",
            "start": "08:15:00", "end": f"09:{index:02}:00",
            "bathers": index, "practitioners": index % 9, "fishingBoats": index % 2,
            "leisureBoats": 2, "sailboats": 1,
            "products": ["sunscreen", "moisturiser"], "sightings": ["plastic", "foam"]
        }
        created.append(client.json("/api/sessions", payload=draft, status=201))
    if created[0]["durationMinutes"] != 45 or created[-1]["durationMinutes"] != 74:
        raise RuntimeError("Les durées enregistrées sont incorrectes.")

    body, expected_import = import_body()
    imported = json.loads(client.call("/api/sessions/import", method="POST", body=body, content_type="text/csv"))
    if imported != expected_import:
        raise RuntimeError("Les résultats de l’import ne correspondent pas aux relevés fournis.")

    forecasts = []
    for _ in range(6):
        if client.json("/api/spots") != catalog:
            raise RuntimeError("Le catalogue a varié pendant le scénario.")
        forecasts.append(client.json("/api/forecasts"))
    if len(forecasts[0]) != len(catalog) or any(tick != forecasts[0] for tick in forecasts):
        raise RuntimeError("Les prévisions d’une même heure sont incohérentes.")

    first = client.json(f"/api/sessions?limit={PAGE_SIZE}")
    second = client.json(f"/api/sessions?limit={PAGE_SIZE}&before={first['next']}")
    journal = [
        {"next": page["next"], "items": [{field: item[field] for field in JOURNAL_FIELDS}
                                        for item in page["items"][:PAGE_SIZE]]}
        for page in (first, second)
    ]
    ids = [item["id"] for page in journal for item in page["items"]]
    if len(ids) != PAGE_SIZE * 2 or ids != sorted(set(ids), reverse=True):
        raise RuntimeError("Le journal contient des pages incomplètes ou des doublons.")

    periods = ("", "?from=2026-11-01&to=2026-12-03", "?from=2026-12-02&to=2026-12-03",
               "?from=2027-01-01")
    stats = [client.json("/api/stats" + period) for period in periods]
    surveys = [client.json(f"/api/spots/{spot_id}/survey{period}")
               for spot_id in (1, 4, 17, 26) for period in periods[:2]]
    first_export = export_rows(client.call("/api/export?from=2026-09-01&to=2026-12-03"))
    second_export = export_rows(client.call("/api/export" + periods[1]))
    header, rows = first_export
    date_column = header.index("date")
    november_onwards = [row for row in rows if "2026-11-01" <= row[date_column] <= "2026-12-03"]
    if len(rows) != 8070 or second_export != (header, november_onwards):
        raise RuntimeError("Les exports par période ne correspondent pas aux relevés attendus.")
    for period_stats, (_, period_rows) in zip(stats, (first_export, second_export)):
        if sum(row["visits"]["sessions"] for row in period_stats) != len(period_rows):
            raise RuntimeError("Les totaux de l’observatoire ne correspondent pas à l’export.")

    document = [catalog, surfers, created, imported, forecasts, journal, stats, surveys, first_export, second_export]
    canonical = json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    return hashlib.sha256(canonical).hexdigest()


def wait_for_health(port, process, deadline):
    startup_deadline = min(deadline, time.monotonic() + 30)
    while time.monotonic() < startup_deadline:
        if process.poll() is not None:
            raise RuntimeError(f"SurfTrack s’est arrêté avant le démarrage (code {process.returncode}).")
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
        try:
            connection.request("GET", "/health")
            with connection.getresponse() as response:
                if response.status == 204:
                    return
        except (OSError, http.client.HTTPException):
            pass
        finally:
            connection.close()
        time.sleep(0.1)
    raise TimeoutError("SurfTrack ne répond pas sur /health.")


def run(source):
    deadline = time.monotonic() + 88
    subprocess.run(["dotnet", "build", "SurfTrack.csproj", "-c", "Release", "--nologo"], cwd=source,
                   check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45)
    dll = source / "bin" / "Release" / "net10.0" / "SurfTrack.dll"
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    with tempfile.TemporaryDirectory(prefix="surftrack-") as directory, tempfile.TemporaryFile() as logs:
        env = os.environ | {
            "Surf__Database": str(Path(directory) / "scenario.sqlite3"),
            "Surf__ForecastAt": "2026-12-03T11:00:00+00:00",
            "Logging__LogLevel__Default": "Warning",
        }
        process = subprocess.Popen(["dotnet", str(dll), "--port", str(port)], cwd=source, env=env,
                                   stdin=subprocess.DEVNULL, stdout=logs, stderr=subprocess.STDOUT)
        client = SurfClient(port, deadline)
        try:
            wait_for_health(port, process, deadline)
            client.call("/__metrics/reset", method="POST", status=204, measured=False)
            start_wall = time.perf_counter()
            start_cpu = time.process_time()
            checksum = workload(client)
            client_cpu_ms = (time.process_time() - start_cpu) * 1000
            wall_ms = (time.perf_counter() - start_wall) * 1000
            metrics = json.loads(client.call("/__metrics", measured=False))
            for name in ("requests", "bytes_in", "bytes_out"):
                observed = getattr(client, name)
                if metrics[name] != observed:
                    raise RuntimeError(f"{name}: serveur={metrics[name]}, client={observed}")
            return {"checksum": checksum, "wall_ms": round(wall_ms, 2),
                    "client_cpu_ms": round(client_cpu_ms, 2), **metrics}
        except Exception as error:
            logs.seek(0, io.SEEK_END)
            logs.seek(max(0, logs.tell() - 6000))
            details = logs.read().decode("utf-8", errors="replace")
            if details.strip():
                error.add_note(details)
            raise
        finally:
            client.connection.close()
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=ROOT / "src", help="Dossier contenant SurfTrack.csproj")
    args = parser.parse_args()
    try:
        metrics = run(args.src.resolve())
    except subprocess.CalledProcessError as error:
        raise RuntimeError(error.stdout.decode("utf-8", errors="replace")) from error
    print(json.dumps(metrics, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
