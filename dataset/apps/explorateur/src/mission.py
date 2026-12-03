import http.client
import json
import time
from threading import RLock

from instrumentation import request
from model import AVERAGE_SAMPLES, MISSION_MINUTES, ROUTE, SENSORS, alert_events, mission_time, route_position, sensor_frame
from services import RequestError, json_bytes
from store import Store


class Mission:
    def __init__(self, directory, metrics, weather_port, hq_port, seed):
        self.metrics = metrics
        self.store = Store(directory, metrics)
        self.lock = RLock()
        self.weather_client = http.client.HTTPConnection("127.0.0.1", weather_port, timeout=5)
        self.hq_client = http.client.HTTPConnection("127.0.0.1", hq_port, timeout=5)
        self.seed = seed
        self.minute = self.store.last_minute()
        self.alerts = self.store.alerts()
        self.receipt = {"received": 0, "last_minute": -1, "digest": None}
        if self.minute < 0:
            self.advance(1)

    def close(self):
        self.weather_client.close()
        self.hq_client.close()
        self.store.close()

    def contact(self, connection, path, payload=None):
        body = json_bytes(payload) if payload is not None else None
        headers = {"Content-Type": "application/json"} if body else {}
        method = "POST" if body else "GET"
        try:
            status, data = request(connection, self.metrics, method, path, body, headers)
        except (OSError, http.client.HTTPException):
            connection.close()
            status, data = request(connection, self.metrics, method, path, body, headers)
        if status != 200:
            raise RequestError(502, "Service de mission indisponible.")
        return json.loads(data)

    def weather(self):
        return self.contact(self.weather_client, f"/forecast?hour={self.minute // 60}")

    def transmit(self, reading):
        self.receipt = self.contact(self.hq_client, "/vigilance", {"samples": [reading._asdict()]})

    def acquire(self, minute):
        signal_at = time.perf_counter() + 0.004
        while time.perf_counter() < signal_at:
            pass
        return sensor_frame(self.seed, minute)

    def advance(self, count):
        with self.lock:
            readings = []
            incidents = []
            ids = [row["id"] for row in self.alerts]
            stop = min(self.minute + count + 1, MISSION_MINUTES)
            for minute in range(self.minute + 1, stop):
                frame = self.acquire(minute)
                readings.extend(frame)
                for event in alert_events(frame):
                    if event["id"] not in ids:
                        incidents.append(event)
                        ids.append(event["id"])
            if readings:
                for reading in readings:
                    self.transmit(reading)
                latest = {row.sensor: row.value for row in frame}
                self.store.record(readings, incidents, latest)
                self.minute = stop - 1
                self.alerts.extend(incidents)
            return {"minute": self.minute, "alerts": len(self.alerts), "hq": self.receipt}

    def telemetry(self):
        readings = self.store.history()
        stats = {}
        for sensor in SENSORS:
            values = [reading.value for reading in readings if reading.sensor == sensor]
            window = values[-AVERAGE_SAMPLES:]
            stats[sensor] = {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": round(sum(values) / len(values), 2),
                "moving_mean": round(sum(window) / len(window), 2),
            }
        by_minute = {}
        for reading in readings:
            by_minute.setdefault(reading.minute, {"minute": reading.minute})[reading.sensor] = reading.value
        history = list(by_minute.values())
        latest = {sensor: history[-1][sensor] for sensor in SENSORS}
        return stats, latest, history

    def dashboard(self):
        stats, latest, history = self.telemetry()
        return {
            "time": mission_time(self.minute),
            "position": route_position(self.minute),
            "route": [dict(day=day, name=name, lat=lat, lon=lon) for day, name, lat, lon in ROUTE],
            "weather": self.weather(),
            "sensors": latest,
            "stats": stats,
            "history": history,
            "alerts": sorted(self.alerts, key=lambda row: (row["minute"], row["id"]), reverse=True)[:12],
            "hq": self.receipt,
        }

    def report(self):
        stats, _, _ = self.telemetry()
        stamp = mission_time(self.minute)
        report = f"STAR COMMAND / NAMIB 121\nJour {stamp['day']:03} à {stamp['clock']}\n\n"
        for sensor, (label, unit) in SENSORS.items():
            info = stats[sensor]
            report += f"{label} : {info['min']}–{info['max']} {unit} / moyenne {info['mean']:.2f}\n"
        report += "\nVIGILANCE\n"
        for event in sorted(self.alerts, key=lambda row: (row["minute"], row["id"])):
            when = mission_time(event["minute"])
            report += f"J{when['day']:03} {when['clock']} — {event['label']}\n"
        return {"text": report}
