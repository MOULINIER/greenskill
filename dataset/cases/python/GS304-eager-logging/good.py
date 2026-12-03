import sys
from statistics import median
from time import perf_counter_ns
import logging


logger = logging.getLogger("cockpit.telemetry")
logger.addHandler(logging.NullHandler())
logger.setLevel(logging.WARNING)


def kernel(sensor_readings):
    total = 0
    for sensor, temperature in sensor_readings:
        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("Reading from %s: %.1f C", sensor, temperature / 10)
        total += temperature
    return total


def checksum(result):
    return result


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 320000
    sensors = tuple(f"probe-{i}" for i in range(32))
    sensor_readings = [(sensors[i % len(sensors)], 170 + i % 300) for i in range(size)]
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
