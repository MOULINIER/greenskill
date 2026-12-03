import sys
from statistics import median
from time import perf_counter_ns


def kernel(water_quality):
    return sum([reading * scale + offset for reading, scale, offset in water_quality])


def checksum(result):
    return result


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 700000
    water_quality = [(1000 + i % 3000, 2 + i % 3, i % 5) for i in range(size)]
    inputs = (water_quality,)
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
