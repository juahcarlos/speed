"""Shared logic for the download speed checker."""

import argparse
import statistics
import sys
from collections.abc import Callable

Fetch = Callable[[str], tuple[float, int]]


def positive_int(value: str) -> int:
    """Argparse type: integer greater than zero."""
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return number


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--count", type=positive_int, default=10)
    return parser.parse_args()


def run_requests(
    fetch: Fetch, url: str, count: int
) -> tuple[list[float], int, int]:
    """Make `count` sequential requests.

    Returns times, total bytes and the number of failed requests.
    """
    times: list[float] = []
    total_size = 0
    failed = 0
    for i in range(count):
        print(".", end="", flush=True)  # visible timeline
        try:
            elapsed, size = fetch(url)
        except Exception as e:  # noqa: BLE001
            print(
                "\n\n !!! --- ERROR --- !!! "
                f"{__file__} -.run_requests request {i + 1} e={e}\n\n"
            )
            failed += 1
            continue
        times.append(elapsed)
        total_size += size
    return times, total_size, failed


def format_report(times: list[float], total_size: int, failed: int) -> str:
    """Build the text report from timings, total size and failures."""
    mb = total_size / 1024 / 1024
    total = len(times) + failed
    return "\n".join(
        [
            f"Average request time: {statistics.mean(times):.3f} s",
            f"Median: {statistics.median(times):.3f} s",
            f"Min/max: {min(times):.3f} / {max(times):.3f} s",
            f"Total downloaded: {mb:.2f} MB",
            f"Download speed: {mb / sum(times):.2f} MB/s",
            f"Failed requests: {failed} of {total}",
        ]
    )


def main(fetch: Fetch) -> None:
    """Run the benchmark with the given fetch function."""
    args = parse_args()
    times, total_size, failed = run_requests(fetch, args.url, args.count)
    if not times:
        sys.exit("All requests failed")
    print(f"\n{format_report(times, total_size, failed)}")
