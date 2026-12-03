import sys
from statistics import median
from time import perf_counter_ns
from contextlib import closing
import sqlite3


def create_session_catalogue(database, size):
    database.executescript('''
        CREATE TABLE spots (spot_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE surf_sessions (
            session_id INTEGER PRIMARY KEY,
            spot_id INTEGER NOT NULL REFERENCES spots(spot_id),
            duration_min INTEGER NOT NULL
        );
        CREATE INDEX surf_sessions_spot ON surf_sessions(spot_id);
    ''')
    with database:
        database.executemany("INSERT INTO spots VALUES (?, ?)", (
            (spot, f"Spot {spot}") for spot in range(size)
        ))
        database.executemany("INSERT INTO surf_sessions VALUES (?, ?, ?)", (
            (i, i % size, 20 + i % 145)
            for i in range(size * 5)
            if i % size % 11 != 0
        ))


def kernel(database):
    spots = database.execute("SELECT spot_id FROM spots ORDER BY spot_id").fetchall()
    activity = []
    for (spot,) in spots:
        counts = database.execute(
            "SELECT COUNT(*), COALESCE(SUM(duration_min), 0) FROM surf_sessions WHERE spot_id = ?",
            (spot,),
        ).fetchone()
        activity.append((spot, *counts))
    return activity


def checksum(result):
    return sum((spot + 1) * (count + minutes) for spot, count, minutes in result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 14500
    with closing(sqlite3.connect(":memory:")) as database:
        create_session_catalogue(database, size)
        inputs = (database,)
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
