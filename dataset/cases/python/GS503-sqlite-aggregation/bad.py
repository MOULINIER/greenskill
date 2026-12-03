import sys
from statistics import median
from time import perf_counter_ns
from contextlib import closing
import sqlite3


def create_session_catalogue(database, size):
    database.execute('''
        CREATE TABLE surf_sessions (
            session_id INTEGER PRIMARY KEY,
            duration_min INTEGER NOT NULL,
            verified INTEGER NOT NULL
        )
    ''')
    with database:
        database.executemany("INSERT INTO surf_sessions VALUES (?, ?, ?)", (
            (i, 20 + i % 145, int(i % 5 != 0)) for i in range(size)
        ))


def kernel(database):
    durations = database.execute(
        "SELECT duration_min FROM surf_sessions WHERE verified = 1"
    ).fetchall()
    return len(durations), sum(duration for (duration,) in durations)


def checksum(result):
    return (result[0] << 64) | result[1]


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 480000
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
