import sys
from statistics import median
from time import perf_counter_ns
from collections import deque


def kernel(sensor_readings):
    inbox = deque(sensor_readings)
    frames = []
    while inbox:
        sensor_id, temperature = inbox.popleft()
        frames.append((sensor_id << 12) | temperature)
    return frames


def checksum(result):
    return sum(result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 23000
    sensor_readings = [(i % 64, 170 + i % 300) for i in range(size)]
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
