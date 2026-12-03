import sys
from statistics import median
from time import perf_counter_ns
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


INSERT_READING = "INSERT INTO sensor_readings VALUES (?, ?, ?)"


def create_archive(path):
    database = sqlite3.connect(path)
    try:
        database.execute("PRAGMA journal_mode = WAL")
        database.execute("PRAGMA synchronous = FULL")
        database.execute('''
            CREATE TABLE sensor_readings (
                recorded_at INTEGER PRIMARY KEY,
                probe_id INTEGER NOT NULL,
                temperature INTEGER NOT NULL
            )
        ''')
    except BaseException:
        database.close()
        raise
    return database


def kernel(database, readings):
    for reading in readings:
        database.execute(INSERT_READING, reading)
        database.commit()
    return database.execute(
        "SELECT COUNT(*), COALESCE(SUM(temperature), 0) FROM sensor_readings"
    ).fetchone()


def checksum(result):
    return (result[0] << 64) | result[1]


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    with TemporaryDirectory() as directory, closing(create_archive(Path(directory) / "cockpit.db")) as database:
        readings = [(1764720000 + i, i % 12, 170 + i % 300) for i in range(size)]
        inputs = (database, readings)
        samples = []
        for iteration in range(10):
            with database:
                database.execute("DELETE FROM sensor_readings")
            start = perf_counter_ns()
            result = kernel(*inputs)
            elapsed = perf_counter_ns() - start
            if iteration >= 3:
                samples.append(elapsed)
            if iteration < 9:
                del result

        print(f"checksum={checksum(result):x}")
        print(f"kernel_ns={median(samples)}")


if __name__ == "__main__":
    main()
