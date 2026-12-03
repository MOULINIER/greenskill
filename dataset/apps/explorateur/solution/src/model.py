import random
from typing import NamedTuple


MISSION_MINUTES = 121 * 24 * 60
DEPARTURE_HOUR = 13
TREND_SAMPLES = 24
AVERAGE_SAMPLES = 12

SENSORS = {
    "temperature": ("Température", "°C"),
    "humidity": ("Hygrométrie", "%"),
    "wind": ("Vent", "km/h"),
    "pulse": ("Pouls", "bpm"),
    "phone": ("Téléphone", "%"),
    "radio": ("Radio", "%"),
    "solar": ("Panneau solaire", "%"),
    "robot": ("Détection CH2019", ""),
}
SENSOR_ORDER = {name: index for index, name in enumerate(SENSORS)}
ALERT_LABELS = {
    "storm": "Tempête de sable · vent fort",
    "snake": "Serpent détecté par CH2019",
    "heat": "Vigilance chaleur · pouls et température élevés",
}
ROUTE = (
    (1, "Sesriem", -24.4822, 15.7991),
    (31, "Sossusvlei", -24.7617, 15.2930),
    (61, "Solitaire", -23.8941, 16.0046),
    (91, "Mirabib", -23.4753, 15.3836),
    (121, "Homeb", -23.6360, 15.1910),
)


class Reading(NamedTuple):
    minute: int
    sensor: str
    value: int


def mission_time(minute):
    day, within_day = divmod(minute, 24 * 60)
    hour, mins = divmod((DEPARTURE_HOUR * 60 + within_day) % (24 * 60), 60)
    return {"day": day + 1, "clock": f"{hour:02}:{mins:02}", "minute": minute}


def route_position(minute):
    day = 1 + minute / (24 * 60)
    for (start, name, lat, lon), (end, destination, next_lat, next_lon) in zip(ROUTE, ROUTE[1:]):
        if day < end:
            fraction = (day - start) / (end - start)
            return {
                "lat": round(lat + (next_lat - lat) * fraction, 5),
                "lon": round(lon + (next_lon - lon) * fraction, 5),
                "departure": name,
                "destination": destination,
            }
    _, name, lat, lon = ROUTE[-1]
    return {"lat": lat, "lon": lon, "departure": name, "destination": "Arrivée"}


def sensor_frame(seed, minute):
    rng = random.Random(seed + minute)
    hour = (DEPARTURE_HOUR + minute // 60) % 24
    temperature = 40 - abs(hour - 14) * 2 + rng.randrange(-2, 3)
    gust = 35 if 42 <= minute % 83 <= 49 else 0
    activity = 36 if 24 <= minute % 59 <= 33 else 0
    values = (
        temperature,
        min(94, 17 + max(0, 38 - temperature) * 2 + rng.randrange(8)),
        15 + gust + rng.randrange(9),
        75 + activity + rng.randrange(12),
        96 - minute % 88,
        89 - (minute // 2) % 75,
        min(100, 25 + max(0, 6 - abs(hour - 12)) * 13 + rng.randrange(5)),
        int(15 <= minute % 47 <= 17),
    )
    return [Reading(minute, sensor, value) for sensor, value in zip(SENSORS, values)]


def alert_events(frame):
    minute = frame[0].minute
    values = {row.sensor: row.value for row in frame}
    signals = {
        "storm": values["wind"] >= 50,
        "snake": bool(values["robot"]),
        "heat": values["temperature"] >= 38 and values["pulse"] >= 115,
    }
    return [
        {"id": f"{minute // 60}:{kind}", "minute": minute, "kind": kind, "label": ALERT_LABELS[kind]}
        for kind, active in signals.items()
        if active
    ]


def forecast(hour):
    def estimate(period):
        clock_hour = (DEPARTURE_HOUR + period) % 24
        wind = 48 if period % 4 == 1 else 19
        return {
            "hour": f"{clock_hour:02}:00",
            "temperature": 42 - abs(clock_hour - 14) * 2,
            "wind": wind,
            "condition": "Rafales de sable" if wind >= 45 else "Ciel dégagé",
        }

    return {"current": estimate(hour), "next": [estimate(hour + offset) for offset in range(1, 4)]}
