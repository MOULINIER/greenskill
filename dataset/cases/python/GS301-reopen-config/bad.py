import sys
from statistics import median
from time import perf_counter_ns
import json
from pathlib import Path
from tempfile import TemporaryDirectory


def read_calibration(path):
    with path.open(encoding="utf-8") as profile:
        return json.load(profile)


def kernel(sensor_readings, profile_path):
    calibrated = []
    for sensor, reading in sensor_readings:
        profile = read_calibration(profile_path)
        calibrated.append(reading + profile[sensor])
    return calibrated


def checksum(result):
    return sum(result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 1100
    with TemporaryDirectory() as directory:
        profile_path = Path(directory) / "calibration.json"
        profile = {f"probe-{i}": (i % 9) - 4 for i in range(32)}
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        sensors = tuple(profile)
        sensor_readings = [(sensors[i % len(sensors)], 170 + i % 300) for i in range(size)]
        inputs = (sensor_readings, profile_path)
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
