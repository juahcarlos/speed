"""Measure download speed of a URL with sequential requests (urllib)."""

import time
import urllib.request

from common import main

CHUNK_SIZE = 64 * 1024
TIMEOUT = 30


def fetch(url: str) -> tuple[float, int]:
    print("test pl 2")
    """Download the full response body.

    Returns elapsed seconds and the number of bytes received.
    """
    start = time.perf_counter()
    size = 0
    with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
        while chunk := resp.read(CHUNK_SIZE):
            size += len(chunk)
    return time.perf_counter() - start, size


if __name__ == "__main__":
    main(fetch)
