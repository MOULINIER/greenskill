import sys
from statistics import median
from time import perf_counter_ns
from functools import cache


def kernel(route_requests, closed):
    @cache
    def routes(column, row):
        if (column, row) in closed:
            return 0
        if column == 0 or row == 0:
            return 1
        return routes(column - 1, row) + routes(column, row - 1)

    total = sum(routes(column, row) for column, row in route_requests)
    routes.cache_clear()
    return total


def checksum(result):
    return result


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 240
    route_requests = [(5 + i % 3, 5 + (i // 3) % 4) for i in range(size)]
    inputs = (route_requests, frozenset({(2, 4), (5, 2)}))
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
