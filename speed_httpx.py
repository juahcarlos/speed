"""Measure download speed of a URL with sequential requests (httpx)."""

import httpx

from common import main

CHUNK_SIZE = 64 * 1024
TIMEOUT = 30


def fetch(url: str) -> tuple[float, int]:
    """Download the full response body.

    Returns elapsed seconds and the number of bytes received.
    """
    size = 0
    with httpx.stream(
        "GET", url, timeout=TIMEOUT, follow_redirects=True
    ) as resp:
        resp.raise_for_status()
        for chunk in resp.iter_raw(CHUNK_SIZE):
            size += len(chunk)
    return resp.elapsed.total_seconds(), size


if __name__ == "__main__":
    main(fetch)
