"""Tests for common.py and for fetch() of both versions."""

import threading
import urllib.error
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest

import common
import speed
import speed_httpx


def test_parse_args_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Count defaults to 10."""
    monkeypatch.setattr("sys.argv", ["speed", "http://x"])
    args = common.parse_args()
    assert args.url == "http://x"
    assert args.count == 10


def test_parse_args_count(monkeypatch: pytest.MonkeyPatch) -> None:
    """Count is taken from --count."""
    monkeypatch.setattr("sys.argv", ["speed", "http://x", "--count", "3"])
    assert common.parse_args().count == 3


def test_run_requests_collects_results(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Times and sizes are accumulated, one dot per request."""
    times, total, failed = common.run_requests(
        lambda url: (0.5, 100), "http://x", 3
    )
    assert times == [0.5, 0.5, 0.5]
    assert total == 300
    assert failed == 0
    assert capsys.readouterr().out == "..."


def test_run_requests_skips_failures(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A failed request is logged and counted, others still run."""
    calls = iter([(1.0, 10), None, (2.0, 20)])

    def fetch(url: str) -> tuple[float, int]:
        item = next(calls)
        if item is None:
            raise OSError("boom")
        return item

    times, total, failed = common.run_requests(fetch, "http://x", 3)
    assert times == [1.0, 2.0]
    assert total == 30
    assert failed == 1
    out = capsys.readouterr().out
    assert "!!! --- ERROR --- !!!" in out
    assert "common.py -.run_requests request 2 e=boom" in out


def test_format_report() -> None:
    """Report contains all computed values."""
    report = common.format_report([1.0, 2.0, 3.0], 3 * 1024 * 1024, failed=1)
    assert "Average request time: 2.000 s" in report
    assert "Median: 2.000 s" in report
    assert "Min/max: 1.000 / 3.000 s" in report
    assert "Total downloaded: 3.00 MB" in report
    assert "Download speed: 0.50 MB/s" in report
    assert "Failed requests: 1 of 4" in report


def test_main_prints_report(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Main prints the report after the dots."""
    monkeypatch.setattr("sys.argv", ["speed", "http://x", "--count", "2"])
    common.main(lambda url: (1.0, 1024 * 1024))
    out = capsys.readouterr().out
    assert out.startswith("..\nAverage request time: 1.000 s")
    assert "Download speed: 1.00 MB/s" in out


def test_main_all_failed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Main exits with an error when every request fails."""
    monkeypatch.setattr("sys.argv", ["speed", "http://x", "--count", "2"])

    def fetch(url: str) -> tuple[float, int]:
        raise OSError("boom")

    with pytest.raises(SystemExit) as exc:
        common.main(fetch)
    assert exc.value.code == "All requests failed"


BODY_SIZE = 200_000


class Handler(BaseHTTPRequestHandler):
    """Serve a fixed body on /ok and 404 on everything else."""

    def do_GET(self) -> None:  # noqa: N802
        """Handle GET requests."""
        if self.path != "/ok":
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(BODY_SIZE))
        self.end_headers()
        self.wfile.write(b"x" * BODY_SIZE)

    def log_message(self, format: str, *args: object) -> None:
        """Silence request logging."""


@pytest.fixture(scope="module")
def base_url() -> Iterator[str]:
    """Start a local server and yield its base URL."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize(
    "fetch",
    [speed.fetch, speed_httpx.fetch],
    ids=["urllib", "httpx"],
)
def test_fetch_ok(fetch: common.Fetch, base_url: str) -> None:
    """Both clients download the full body and report elapsed time."""
    elapsed, size = fetch(f"{base_url}/ok")
    assert size == BODY_SIZE
    assert elapsed > 0


@pytest.mark.parametrize(
    ("fetch", "error"),
    [
        (speed.fetch, urllib.error.HTTPError),
        (speed_httpx.fetch, httpx.HTTPStatusError),
    ],
    ids=["urllib", "httpx"],
)
def test_fetch_http_error(
    fetch: common.Fetch, error: type[Exception], base_url: str
) -> None:
    """Both clients raise their HTTP-specific exception for a 404."""
    with pytest.raises(error):
        fetch(f"{base_url}/missing")
