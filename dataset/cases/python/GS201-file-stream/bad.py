import sys
from statistics import median
from time import perf_counter_ns
from pathlib import Path
from tempfile import TemporaryDirectory


def create_archive(path, size):
    block = [f"probe-{i:02d},{200 + i % 31},{730 + i}\n" for i in range(256)]
    full_blocks, remaining = divmod(size, len(block))
    with path.open("w", encoding="ascii", newline="\n") as archive:
        payload = "".join(block)
        for _ in range(full_blocks):
            archive.write(payload)
        archive.writelines(block[:remaining])


def kernel(path):
    with path.open(encoding="ascii", newline="") as archive:
        return len(archive.read().splitlines())


def checksum(result):
    return result


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 1100000
    with TemporaryDirectory() as directory:
        path = Path(directory) / "observations.csv"
        create_archive(path, size)
        inputs = (path,)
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
