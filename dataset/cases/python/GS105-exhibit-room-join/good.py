import sys
from statistics import median
from time import perf_counter_ns


def kernel(exhibits, rooms):
    room_names = dict(rooms)
    visitor_index = []
    for exhibit_id, assigned_room in exhibits:
        name = room_names.get(assigned_room)
        if name is not None:
            visitor_index.append((exhibit_id, name))
    return visitor_index


def checksum(result):
    return sum(exhibit_id * len(name) for exhibit_id, name in result)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 250000
    rooms = [(i, f"Gallery {i + 1}") for i in range(32)]
    exhibits = [(i, i % len(rooms)) for i in range(size)]
    inputs = (exhibits, rooms)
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
