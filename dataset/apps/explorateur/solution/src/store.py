import json

from instrumentation import open_database
from model import ALERT_LABELS, Reading, SENSORS, TREND_SAMPLES
from summaries import accumulate


RAW_MINUTES = 180
ROWS_PER_INSERT = 250


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS telemetry (
           minute INTEGER NOT NULL, sensor TEXT NOT NULL, value INTEGER NOT NULL,
           PRIMARY KEY (minute, sensor))""",
    """CREATE TABLE IF NOT EXISTS alerts (
           id TEXT PRIMARY KEY, minute INTEGER NOT NULL, kind TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS excursions (id INTEGER PRIMARY KEY, name TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS equipment (
           id TEXT PRIMARY KEY, name TEXT NOT NULL, present INTEGER NOT NULL, minimum_charge INTEGER)""",
    """CREATE TABLE IF NOT EXISTS batteries (equipment_id TEXT PRIMARY KEY, charge INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS excursion_items (
           excursion_id INTEGER NOT NULL, equipment_id TEXT NOT NULL, ordinal INTEGER NOT NULL,
           PRIMARY KEY (excursion_id, ordinal))""",
    """CREATE TABLE IF NOT EXISTS tasks (
           id INTEGER PRIMARY KEY, day INTEGER NOT NULL, label TEXT NOT NULL, done INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS telemetry_summary (
           id INTEGER PRIMARY KEY CHECK (id = 1), summary TEXT NOT NULL)""",
)

GEAR = (
    ("water", "Réserve d’eau", 1, None),
    ("firstaid", "Trousse de secours", 1, None),
    ("phone", "Téléphone satellite", 1, 40),
    ("radio", "Radio VHF", 1, 45),
    ("solar", "Panneau solaire portable", 1, 25),
    ("lamp", "Lampe frontale", 0, 30),
    ("compass", "Boussole", 1, None),
)


def row_check(item):
    return {
        "id": item["id"],
        "name": item["name"],
        "present": bool(item["present"]),
        "charge": item["charge"],
        "minimum_charge": item["minimum_charge"],
        "ready": bool(item["present"]) and (
            item["minimum_charge"] is None
            or item["charge"] is not None and item["charge"] >= item["minimum_charge"]
        ),
    }


class Store:
    def __init__(self, directory, metrics):
        self.db = open_database(directory / "mission.sqlite3", metrics, check_same_thread=False)
        try:
            self.initialize()
            (directory / "telemetrie.csv").unlink(missing_ok=True)
        except Exception:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def initialize(self):
        with self.db as db:
            for statement in SCHEMA:
                db.execute(statement)
            if db.execute("SELECT id FROM excursions LIMIT 1").fetchone() is None:
                self.seed(db)
            if db.execute("SELECT id FROM telemetry_summary WHERE id = 1").fetchone() is None:
                boundary = db.execute(
                    "SELECT COALESCE(MAX(minute), -1) FROM ("
                    "SELECT minute FROM telemetry GROUP BY minute HAVING COUNT(*) = ?)",
                    (len(SENSORS),),
                ).fetchone()[0]
                db.execute("DELETE FROM telemetry WHERE minute > ?", (boundary,))
                rows = db.execute("SELECT minute, sensor, value FROM telemetry ORDER BY minute")
                self.save_summary(db, accumulate({}, (Reading(*row) for row in rows)))
                db.execute("DELETE FROM telemetry WHERE minute <= ?", (boundary - RAW_MINUTES,))

    def seed(self, db):
        db.execute("INSERT INTO excursions VALUES (1, 'Reconnaissance des dunes'), (2, 'Relève au point radio')")
        for gear in GEAR:
            db.execute("INSERT INTO equipment VALUES (?, ?, ?, ?)", gear)
        for excursion, items in (
            (1, ("water", "firstaid", "phone", "radio", "solar", "compass")),
            (2, ("water", "radio", "lamp", "compass")),
        ):
            for ordinal, gear_id in enumerate(items):
                db.execute("INSERT INTO excursion_items VALUES (?, ?, ?)", (excursion, gear_id, ordinal))
        db.execute("INSERT INTO batteries VALUES ('lamp', 82)")
        db.execute(
            "INSERT INTO tasks (day, label, done) VALUES "
            "(1, 'Vérifier la liaison Star Command', 0), (1, 'Contrôler la réserve d’eau', 0), "
            "(2, 'Relever les traces près du bivouac', 0)"
        )

    def last_minute(self):
        return self.db.execute("SELECT COALESCE(MAX(minute), -1) FROM telemetry").fetchone()[0]

    def summary(self):
        return json.loads(self.db.execute("SELECT summary FROM telemetry_summary WHERE id = 1").fetchone()[0])

    def save_summary(self, db, summary):
        db.execute(
            "INSERT INTO telemetry_summary VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET summary = excluded.summary",
            (json.dumps(summary, separators=(",", ":")),),
        )

    def record(self, readings, alerts, latest, summary):
        with self.db as db:
            for offset in range(0, len(readings), ROWS_PER_INSERT):
                group = readings[offset:offset + ROWS_PER_INSERT]
                fields = ", ".join(["(?, ?, ?)"] * len(group))
                parameters = tuple(value for reading in group for value in reading)
                db.execute("INSERT INTO telemetry VALUES " + fields, parameters)
            self.record_status(db, alerts, latest)
            self.save_summary(db, summary)
            db.execute("DELETE FROM telemetry WHERE minute <= ?", (readings[-1].minute - RAW_MINUTES,))

    def record_status(self, db, alerts, latest):
        for alert in alerts:
            db.execute(
                "INSERT OR REPLACE INTO alerts VALUES (?, ?, ?)",
                (alert["id"], alert["minute"], alert["kind"]),
            )
        db.execute(
            "INSERT INTO batteries VALUES ('phone', ?), ('radio', ?), ('solar', ?) "
            "ON CONFLICT(equipment_id) DO UPDATE SET charge = excluded.charge",
            (latest["phone"], latest["radio"], latest["solar"]),
        )

    def recent(self, minute):
        rows = self.db.execute(
            "SELECT minute, sensor, value FROM telemetry WHERE minute > ? ORDER BY minute",
            (minute - TREND_SAMPLES,),
        )
        return [Reading(*row) for row in rows]

    def alerts(self):
        with self.db as db:
            return [
                {**row, "label": ALERT_LABELS[row["kind"]]} for row in db.execute(
                    "SELECT id, minute, kind FROM alerts ORDER BY minute, id"
                )
            ]

    def excursions(self):
        with self.db as db:
            return [dict(row) for row in db.execute("SELECT id, name FROM excursions ORDER BY id")]

    def checklist(self, excursion):
        rows = self.db.execute(
            """SELECT x.name AS excursion_name, e.id, e.name, e.present, e.minimum_charge, b.charge
               FROM excursions AS x
               LEFT JOIN excursion_items AS i ON i.excursion_id = x.id
               LEFT JOIN equipment AS e ON e.id = i.equipment_id
               LEFT JOIN batteries AS b ON b.equipment_id = e.id
               WHERE x.id = ? ORDER BY i.ordinal""",
            (excursion,),
        ).fetchall()
        if not rows:
            return None
        results = [row_check(row) for row in rows if row["id"] is not None]
        return {"id": excursion, "name": rows[0]["excursion_name"], "items": results, "ready": all(row["ready"] for row in results)}

    def tasks(self):
        with self.db as db:
            return [
                {**task, "done": bool(task["done"])} for task in db.execute(
                    "SELECT id, day, label, done FROM tasks ORDER BY day, id"
                )
            ]

    def add_task(self, day, label):
        with self.db as db:
            task_id = db.execute("INSERT INTO tasks (day, label, done) VALUES (?, ?, 0)", (day, label)).lastrowid
            return {"id": task_id, "day": day, "label": label, "done": False}

    def set_task(self, task_id, done):
        with self.db as db:
            return db.execute("UPDATE tasks SET done = ? WHERE id = ?", (int(done), task_id)).rowcount > 0
