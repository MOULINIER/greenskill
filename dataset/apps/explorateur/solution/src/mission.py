import http.client
import json
import time
from collections import deque
from threading import RLock

from instrumentation import request
from model import MISSION_MINUTES, ROUTE, SENSORS, TREND_SAMPLES, alert_events, mission_time, route_position, sensor_frame
from services import RequestError, json_bytes
from store import Store
from summaries import accumulate, describe


class Mission:
    def __init__(self, directory, metrics, weather_port, hq_port, seed):
        self.metrics = metrics
        self.store = Store(directory, metrics)
        self.lock = RLock()
        self.weather_client = http.client.HTTPConnection("127.0.0.1", weather_port, timeout=5)
        self.hq_client = http.client.HTTPConnection("127.0.0.1", hq_port, timeout=5)
        self.weather_hour = None
        self.forecast = None
        self.seed = seed
        self.minute = self.store.last_minute()
        self.summary = self.store.summary()
        self.frames = deque(self.group_frames(self.store.recent(self.minute)), maxlen=TREND_SAMPLES)
        self.alerts = self.store.alerts()
        self.alert_ids = {row["id"] for row in self.alerts}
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
        hour = self.minute // 60
        if self.weather_hour != hour:
            self.forecast = self.contact(self.weather_client, f"/forecast?hour={hour}")
            self.weather_hour = hour
        return self.forecast

    def transmit(self, readings):
        self.receipt = self.contact(
            self.hq_client, "/vigilance", {"samples": [reading._asdict() for reading in readings]},
        )

    def acquire(self, minute):
        time.sleep(0.004)
        return sensor_frame(self.seed, minute)

    def advance(self, count):
        with self.lock:
            readings = []
            incidents = []
            new_ids = set()
            stop = min(self.minute + count + 1, MISSION_MINUTES)
            for minute in range(self.minute + 1, stop):
                frame = self.acquire(minute)
                readings.extend(frame)
                for event in alert_events(frame):
                    if event["id"] not in self.alert_ids and event["id"] not in new_ids:
                        incidents.append(event)
                        new_ids.add(event["id"])
            if readings:
                self.transmit(readings)
                latest = {row.sensor: row.value for row in frame}
                summary = accumulate(self.summary, readings)
                self.store.record(readings, incidents, latest, summary)
                self.minute = stop - 1
                self.summary = summary
                self.frames.extend(self.group_frames(readings))
                self.alerts.extend(sorted(incidents, key=lambda row: (row["minute"], row["id"])))
                self.alert_ids.update(new_ids)
            return {"minute": self.minute, "alerts": len(self.alerts), "hq": self.receipt}

    @staticmethod
    def group_frames(readings):
        by_minute = {}
        for reading in readings:
            by_minute.setdefault(reading.minute, {"minute": reading.minute})[reading.sensor] = reading.value
        return by_minute.values()

    def dashboard(self):
        return {
            "time": mission_time(self.minute),
            "position": route_position(self.minute),
            "route": [dict(day=day, name=name, lat=lat, lon=lon) for day, name, lat, lon in ROUTE],
            "weather": self.weather(),
            "sensors": {sensor: self.frames[-1][sensor] for sensor in SENSORS},
            "stats": describe(self.summary),
            "history": list(self.frames),
            "alerts": list(reversed(self.alerts[-12:])),
            "hq": self.receipt,
        }

    def report(self):
        stats = describe(self.summary)
        stamp = mission_time(self.minute)
        lines = [f"STAR COMMAND / NAMIB 121\nJour {stamp['day']:03} à {stamp['clock']}\n\n"]
        for sensor, (label, unit) in SENSORS.items():
            info = stats[sensor]
            lines.append(f"{label} : {info['min']}–{info['max']} {unit} / moyenne {info['mean']:.2f}\n")
        lines.append("\nVIGILANCE\n")
        for event in self.alerts:
            when = mission_time(event["minute"])
            lines.append(f"J{when['day']:03} {when['clock']} — {event['label']}\n")
        return {"text": "".join(lines)}
