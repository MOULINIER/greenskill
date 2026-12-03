import sys
from statistics import median
from time import perf_counter_ns


def kernel(sensor_readings, registered_sensors):
    registered_sensors = set(registered_sensors)
    accepted = []
    for sensor_id, temperature in sensor_readings:
        if sensor_id in registered_sensors:
            accepted.append(temperature)
    return accepted


def checksum(result):
    return sum(result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 360000
    registered_sensors = list(range(48))
    sensor_readings = [(i % 64, 170 + i % 300) for i in range(size)]
    inputs = (sensor_readings, registered_sensors)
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
