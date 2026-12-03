import sys
from statistics import median
from time import perf_counter_ns
from random import Random


def temperature(reading):
    return reading[1]


def kernel(sensor_readings):
    if not sensor_readings:
        return None
    return sorted(sensor_readings, key=temperature)[0]


def checksum(result):
    if result is None:
        return 0
    return ((result[0] + 1) << 16) | (result[1] & 0xFFFF)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 640000
    random = Random(1978)
    sensor_readings = [(i, random.randrange(-80, 490)) for i in range(size)]
    inputs = (sensor_readings,)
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
