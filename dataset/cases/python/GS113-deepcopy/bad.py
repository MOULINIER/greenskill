import sys
from statistics import median
from time import perf_counter_ns
from copy import deepcopy
import json
from zlib import crc32


def kernel(surf_sessions):
    publication = []
    for session in surf_sessions:
        entry = deepcopy(session)
        del entry["account_id"]
        publication.append(entry)
    return publication


def checksum(result):
    return sum(crc32(json.dumps(session, sort_keys=True).encode("utf-8")) for session in result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 14000
    spots = (("Lacanau", "FR"), ("Ericeira", "PT"))
    surf_sessions = [
        {
            "account_id": i,
            "spot": spots[i % len(spots)],
            "measurements": tuple(100 + (i + offset) % 90 for offset in range(8)),
        }
        for i in range(size)
    ]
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
