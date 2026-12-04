# Flespi gateway python library

[![PyPI version](https://img.shields.io/pypi/v/flespi-gateway)](https://pypi.org/project/flespi-gateway/)
[![Python versions](https://img.shields.io/pypi/pyversions/flespi-gateway)](https://pypi.org/project/flespi-gateway/)
[![Documentation Status](https://readthedocs.org/projects/flespi-gateway/badge/?version=latest)](https://flespi-gateway.readthedocs.io/en/latest/)
[![CI](https://github.com/vlavrik/flespi-gateway/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/vlavrik/flespi-gateway/actions/workflows/ci.yml)
[![License](https://img.shields.io/pypi/l/flespi-gateway)](https://github.com/vlavrik/flespi-gateway/blob/main/LICENSE)

**flespi-gateway** is a Python wrapper for the device endpoints of the [flespi](https://flespi.com) gateway REST API.

```python
>>> from flespi_gateway import Device
>>> with Device(device_number=device_number, flespi_token=flespi_token) as dv:
...     telemetry = dv.get_telemetry()
>>> print(telemetry)
{'result': [{'id': xxxxxx,
   'telemetry': {'battery.current': {'ts': 1609521935, 'value': 0},
    'battery.voltage': {'ts': 1609521935, 'value': 4.049},
    'can.absolute.load': {'ts': 1609327396, 'value': 23}}}]}
```

## Reading messages

```python
for batch in dv.iter_messages_since(from_ts=1700000000, count=1000):
    for message in batch:
        ...
```

`iter_messages_since` pages through the device storage in chronological order between explicit `from`/`to` bounds.

## Errors, timeouts and retries

- Every request has a timeout (default 10 s to connect, 60 s to read).
- Rate-limited (429) and server-error (500, 502, 503, 504) responses and connection errors are retried with exponential backoff (default 3 retries). A `Retry-After` header is honoured.
- A request that still fails raises an exception. Methods never return `None`.
  - `FlespiAPIError` is raised for an error status, with `status_code`, `reason` and `path` attributes.
  - `FlespiConnectionError` is raised when there is no response, such as a network failure or timeout.
  - Both subclass `FlespiError`.

```python
from flespi_gateway import Device, FlespiAPIError

dv = Device(device_number, flespi_token, timeout=(5, 30), retries=5, backoff_factor=0.5)
try:
    logs = dv.get_logs(reverse=True, count=20)  # last 20 records of the past 24 hours
except FlespiAPIError as exc:
    if exc.status_code == 401:
        ...  # token invalid or expired
```

## Installation

flespi-gateway is available on PyPI and supports Python 3.9+:

```console
$ python3 -m pip install flespi-gateway
```

or with [uv](https://docs.astral.sh/uv/):

```console
$ uv add flespi-gateway
```

## Releasing

Releases are published to PyPI by GitHub Actions with [Trusted Publishing](https://docs.pypi.org/trusted-publishers/), so no API token is needed.

1. Set `__version__` in `flespi_gateway/__init__.py` and add a changelog entry below.
2. Commit, then tag and push: `git tag -a v0.1.2 -m "flespi-gateway 0.1.2" && git push origin main v0.1.2`.

The [release workflow](.github/workflows/release.yml) checks that the tag matches `__version__`, runs the tests, builds the package and uploads it.

## Changelog

### 0.1.2

- Releases are published from GitHub Actions with PyPI Trusted Publishing. The README describes the release process.
- No code changes.

### 0.1.1

- Documentation builds again on Read the Docs, with usage and API reference pages.
- PyPI page lists supported Python versions and links to the documentation, source and issues.

### 0.1.0

#### Breaking changes

- Failed requests raise `FlespiAPIError` or `FlespiConnectionError` instead of returning `None` or failing with `AttributeError`.
- `iter_messages_since` raises when a page fails. Before, it stopped silently and returned partial results.
- `get_logs` and `get_packets` take `from_ts` and `to_ts` arguments (default: the last 24 hours). Before, they used a fixed 2023 window. The legacy `params=` argument still works.
- `get_settings(all=True)` is now `get_settings(names=None)`. Pass a list of names to fetch specific settings.
- Python 3.9+ is required.

#### Other changes

- One reused HTTP session, a timeout on every request, and retries with backoff on 429 and 5xx responses.
- Logging goes to the `flespi_gateway.gateway` logger instead of the root logger.
- `flespi_gateway.utils` uses the standard library's `zoneinfo`. `pytz` is no longer needed.
- `Device` can be used as a context manager, and has a `close()` method.

## Documentation

The user guide and API reference are on [Read the Docs](https://flespi-gateway.readthedocs.io).
