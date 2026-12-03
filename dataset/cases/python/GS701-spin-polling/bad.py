import sys
from statistics import median
from time import perf_counter_ns
from threading import Event, Thread
from time import sleep


def take_snapshot(acquisition_ms, readings, ready):
    sleep(acquisition_ms / 1000)
    readings.extend((173, 180, 193, 214))
    ready.set()


def kernel(acquisition_ms):
    readings = []
    ready = Event()
    instrument = Thread(target=take_snapshot, args=(acquisition_ms, readings, ready))
    instrument.start()
    while not ready.is_set():
        pass
    instrument.join()
    return readings


def checksum(result):
    return sum(result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    inputs = (size,)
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
