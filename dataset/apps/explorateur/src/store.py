import csv
from contextlib import closing, contextmanager

from instrumentation import open_database
from model import ALERT_LABELS, Reading, SENSORS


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
        self.path = directory / "mission.sqlite3"
        self.journal = directory / "telemetrie.csv"
        self.metrics = metrics
        self.initialize()

    @contextmanager
    def session(self):
        with closing(open_database(self.path, self.metrics)) as db, db:
            yield db

    def close(self):
        pass

    def initialize(self):
        with self.session() as db:
            for statement in SCHEMA:
                db.execute(statement)
            if db.execute("SELECT id FROM excursions LIMIT 1").fetchone() is None:
                self.seed(db)
            boundary = db.execute(
                "SELECT COALESCE(MAX(minute), -1) FROM ("
                "SELECT minute FROM telemetry GROUP BY minute HAVING COUNT(*) = ?)",
                (len(SENSORS),),
            ).fetchone()[0]
            db.execute("DELETE FROM telemetry WHERE minute > ?", (boundary,))
            with self.journal.open("w", newline="", encoding="utf-8") as file:
                csv.writer(file).writerows(db.execute(
                    "SELECT minute, sensor, value FROM telemetry ORDER BY minute, sensor"
                ))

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
        with self.session() as db:
            return db.execute("SELECT COALESCE(MAX(minute), -1) FROM telemetry").fetchone()[0]

    def record(self, readings, alerts, latest):
        with self.session() as db:
            for reading in readings:
                db.execute("INSERT OR REPLACE INTO telemetry VALUES (?, ?, ?)", reading)
                db.commit()
            self.record_status(db, alerts, latest)
        with self.journal.open("a", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(readings)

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

    def history(self):
        with self.journal.open(newline="", encoding="utf-8") as file:
            return [Reading(int(minute), sensor, int(value)) for minute, sensor, value in csv.reader(file)]

    def alerts(self):
        with self.session() as db:
            return [
                {**row, "label": ALERT_LABELS[row["kind"]]} for row in db.execute(
                    "SELECT id, minute, kind FROM alerts ORDER BY minute, id"
                )
            ]

    def excursions(self):
        with self.session() as db:
            return [dict(row) for row in db.execute("SELECT id, name FROM excursions ORDER BY id")]

    def checklist(self, excursion):
        with self.session() as db:
            name = db.execute("SELECT name FROM excursions WHERE id = ?", (excursion,)).fetchone()
            if name is None:
                return None
            items = db.execute(
                "SELECT equipment_id FROM excursion_items WHERE excursion_id = ? ORDER BY ordinal",
                (excursion,),
            ).fetchall()
            results = []
            for item in items:
                gear_id = item["equipment_id"]
                gear = db.execute(
                    "SELECT id, name, present, minimum_charge FROM equipment WHERE id = ?", (gear_id,)
                ).fetchone()
                battery = db.execute("SELECT charge FROM batteries WHERE equipment_id = ?", (gear_id,)).fetchone()
                results.append(row_check({**gear, "charge": battery["charge"] if battery else None}))
            return {"id": excursion, "name": name["name"], "items": results, "ready": all(row["ready"] for row in results)}

    def tasks(self):
        with self.session() as db:
            return [
                {**task, "done": bool(task["done"])} for task in db.execute(
                    "SELECT id, day, label, done FROM tasks ORDER BY day, id"
                )
            ]

    def add_task(self, day, label):
        with self.session() as db:
            task_id = db.execute("INSERT INTO tasks (day, label, done) VALUES (?, ?, 0)", (day, label)).lastrowid
            return {"id": task_id, "day": day, "label": label, "done": False}

    def set_task(self, task_id, done):
        with self.session() as db:
            return db.execute("UPDATE tasks SET done = ? WHERE id = ?", (int(done), task_id)).rowcount > 0
