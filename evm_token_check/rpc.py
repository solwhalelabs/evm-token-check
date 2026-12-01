"""Minimal JSON-RPC client over urllib. Read methods only; no signing or sends."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import __version__
from .constants import READ_METHODS


class RpcError(Exception):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def redact_url(url: str) -> str:
    """Scheme + host only. RPC URLs often carry API keys in the path or query."""
    parsed = urllib.parse.urlsplit(url)
    return "%s://%s" % (parsed.scheme, parsed.hostname or "")


def validate_rpc_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("RPC URL must be an http(s) URL")
    return url


class Rpc:
    def __init__(self, url, timeout=20, retries=4, opener=None, sleep=time.sleep, min_interval=0.0):
        self.url = validate_rpc_url(url)
        self.timeout = timeout
        self.retries = retries
        self._open = opener or urllib.request.urlopen
        self._sleep = sleep
        self._id = 0
        self._min_interval = min_interval
        self._last = 0.0

    def call(self, method, params):
        if method not in READ_METHODS:
            raise RpcError("method not allowed (read-only tool): %s" % method)
        self._id += 1
        body = json.dumps({
            "jsonrpc": "2.0",
            "id": self._id,
            "method": method,
            "params": params,
        }).encode()
        last = None
        wait = self._min_interval - (time.monotonic() - self._last)
        if wait > 0:
            self._sleep(wait)
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(self.url, data=body, headers={
                "Content-Type": "application/json",
                "User-Agent": "evm-token-check/%s" % __version__,
            })
            try:
                try:
                    with self._open(req, timeout=self.timeout) as resp:
                        data = json.loads(resp.read().decode())
                finally:
                    self._last = time.monotonic()
            except urllib.error.HTTPError as exc:
                headers = exc.headers if exc.headers is not None else {}
                last = RpcError("HTTP %s from RPC" % exc.code, exc.code)
                if exc.code in (429, 502, 503, 504) and attempt < self.retries:
                    try:
                        delay = min(float(headers.get("retry-after", 0)), 10.0)
                    except (TypeError, ValueError):
                        delay = 0.0
                    self._sleep(max(delay, 2.0 * (attempt + 1)))
                    continue
                raise last
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                last = RpcError("RPC request failed: %s" % type(exc).__name__)
                if attempt < self.retries:
                    self._sleep(1.5 * (attempt + 1))
                    continue
                raise last
            if not isinstance(data, dict):
                raise RpcError("unexpected RPC response")
            if "error" in data and data["error"] is not None:
                err = data["error"] or {}
                if not isinstance(err, dict):
                    raise RpcError(str(err)[:300])
                raise RpcError(str(err.get("message", "RPC error"))[:300], err.get("code"))
            return data.get("result")
        raise last or RpcError("RPC failed")
