# Download speed checker

Console script that measures download speed of a URL (for example, a heavy
image).

- makes N sequential requests (default: 10) and waits for the full response
  body of each one
- prints average request time, median, min/max, total downloaded size and
  download speed
- shows a dot per request while running (when N > 2)

Two implementations are provided with the same CLI and output:

- standard library only (`urllib`)
- `httpx` (also checks the HTTP status and uses `response.elapsed`)

## Requirements

- Python 3.10+
- `httpx` for the httpx version only: `pip install httpx`
- `pytest`, `ruff`, `mypy` for tests and linting (development only)

## Usage

```
python speed.py <url> [--count N]
```

Always quote the URL, otherwise the shell treats `&` as "run in background"
and cuts the address:

```
python speed.py "https://example.com/big.jpg?a=1&b=2" --count 10
```

Example output:

```
..........
Average request time: 1.382 s
Median: 1.325 s
Min/max: 0.922 / 1.957 s
Total downloaded: 12.39 MB
Download speed: 0.90 MB/s
```

## Run in a virtual environment

```
python -m venv .venv
.venv/bin/pip install httpx
.venv/bin/python speed.py <url> --count 10
```

## Run in Docker

```
docker run --rm -v "$PWD":/app -w /app python:3.13-slim \
  sh -c "pip install -q httpx && python speed.py <url> --count 10"
```

## Tests

Tests use `pytest` and a lbuilt-in test HTTP server themselves (stdlib), so no internet is needed.

```
.venv/bin/pip install pytest
.venv/bin/pytest -q
```

Covered: argument parsing, request loop (including failed requests), report
formatting, `main` and `fetch` (full download and HTTP error).

## Notes

- Requests are strictly sequential, so the speed is total bytes divided by
  total request time.
- The timeout (30 s) applies to each socket read, not to the whole request.
- A failed request is logged and skipped; the report shows how many failed. If all requests fail, the script exits with code 1.