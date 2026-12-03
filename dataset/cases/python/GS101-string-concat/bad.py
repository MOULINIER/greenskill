import sys
from statistics import median
from time import perf_counter_ns
from zlib import crc32


def csv_row(session):
    spot, minutes, water_temp = session
    return f"{spot},{minutes},{water_temp}\n"


def kernel(surf_sessions):
    export = ""
    for session in surf_sessions:
        export += csv_row(session)
    return export


def checksum(result):
    return sum(map(crc32, result.encode("utf-8").splitlines()))


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 65000
    spots = ("La Barre", "La Madrague", "Les Cavaliers", "La Cote des Basques")
    surf_sessions = [(spots[i % len(spots)], 25 + i % 120, 12 + i % 13) for i in range(size)]
    inputs = (surf_sessions,)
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
