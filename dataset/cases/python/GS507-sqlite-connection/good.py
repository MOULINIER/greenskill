import sys
from statistics import median
from time import perf_counter_ns
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def create_calibrations(path):
    with closing(sqlite3.connect(path)) as database, database:
        database.execute("CREATE TABLE stations (station_id INTEGER PRIMARY KEY, offset INTEGER NOT NULL)")
        database.executemany("INSERT INTO stations VALUES (?, ?)", (
            (station, station % 17 - 8) for station in range(64)
        ))


def read_offset(database, station):
    return database.execute("SELECT offset FROM stations WHERE station_id = ?", (station,)).fetchone()[0]


def kernel(path, station_ids):
    offsets = []
    with closing(sqlite3.connect(path)) as database:
        for station in station_ids:
            offsets.append(read_offset(database, station))
    return offsets


def checksum(result):
    return sum(offset + 8 for offset in result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 380
    with TemporaryDirectory() as directory:
        path = Path(directory) / "calibrations.db"
        create_calibrations(path)
        inputs = (path, [i % 64 for i in range(size)])
        samples = []
        for iteration in range(10):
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
