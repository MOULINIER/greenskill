import sys
from statistics import median
from time import perf_counter_ns


def kernel(exhibits):
    catalogue = []
    for accession, year in exhibits:
        if 2006 <= year <= 2046:
            catalogue = catalogue + [accession]
    return catalogue


def checksum(result):
    return sum(result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 8500
    exhibits = [(10000 + i, 1990 + i % 57) for i in range(size)]
    inputs = (exhibits,)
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
