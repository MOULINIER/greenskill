import sys
from statistics import median
from time import perf_counter_ns
from decimal import Context, Decimal, ROUND_HALF_UP


def kernel(donations, cent):
    amounts = []
    for donation in donations:
        currency = Context(prec=18, rounding=ROUND_HALF_UP)
        amounts.append(currency.quantize(donation, cent))
    return amounts


def checksum(result):
    return int(sum(result) * 100)


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 200000
    donations = [Decimal(2501 + i % 20000).scaleb(-3) for i in range(size)]
    inputs = (donations, Decimal("0.01"))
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
