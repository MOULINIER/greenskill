import sys
from statistics import median
from time import perf_counter_ns
import re
from itertools import cycle, islice


def label_pattern(collection):
    return rf"{collection}-(\d{{4}})-[A-Z]{{2}}"


def kernel(labels, collections):
    patterns = {collection: re.compile(label_pattern(collection)) for collection in collections}
    years = []
    for collection, label in labels:
        match = patterns[collection].match(label)
        if match:
            years.append(int(match[1]))
    return years


def checksum(result):
    return sum(result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 105000
    collections = tuple(f"M{i:02}" for i in range(12))
    labels = [
        (collection, f"{collection}-{2006 + i % 41}-FR")
        for i, collection in enumerate(islice(cycle(collections), size))
    ]
    inputs = (labels, collections)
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
