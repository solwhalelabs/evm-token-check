"""Shared offline test helpers. No network is used."""
from __future__ import annotations

import json
import socket
import unittest
from pathlib import Path
from unittest import mock

from evm_token_check.constants import READ_METHODS
from evm_token_check.rpc import RpcError

FIXTURES = Path(__file__).resolve().parent / "fixtures"

TOKEN = "0x1111111111111111111111111111111111111111"
OWNER = "0x2222222222222222222222222222222222222222"
IMPLEMENTATION = "0x3333333333333333333333333333333333333333"
ADMIN = "0x4444444444444444444444444444444444444444"
ZERO = "0x0000000000000000000000000000000000000000"
SENDER = "0x5555555555555555555555555555555555555555"
RECIPIENT = "0x6666666666666666666666666666666666666666"


class NoNetworkTestCase(unittest.TestCase):
    """Fails any test that tries to open a socket."""

    def setUp(self):
        def boom(*_a, **_k):
            raise AssertionError("network access attempted in a test")

        p1 = mock.patch.object(socket.socket, "connect", boom)
        p2 = mock.patch("socket.create_connection", boom)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)


class ScriptedRpc:
    """Returns recorded JSON-RPC results. Raises if a call is not scripted."""

    def __init__(self, responses, url="https://rpc.test.example"):
        self.url = url
        self.calls = []
        self._responses = [dict(item) for item in responses]

    def call(self, method, params):
        self.calls.append((method, params))
        if method not in READ_METHODS:
            raise RpcError("method not allowed (read-only tool): %s" % method)
        for item in self._responses:
            if item.get("used"):
                continue
            if item["method"] != method:
                continue
            if "params" in item and item["params"] != params:
                continue
            item["used"] = True
            if "error" in item:
                err = item["error"]
                if isinstance(err, Exception):
                    raise err
                raise RpcError(str(err.get("message", "RPC error")), err.get("code"))
            return item.get("result")
        raise AssertionError("no scripted response for %s %s" % (method, params))


def encode_uint(value: int) -> str:
    return "0x" + value.to_bytes(32, "big").hex()


def encode_address(address: str) -> str:
    raw = address[2:] if address.startswith("0x") else address
    return "0x" + (("00" * 12) + raw.lower())


def encode_string(text: str) -> str:
    raw = text.encode("utf-8")
    offset = (32).to_bytes(32, "big")
    length = len(raw).to_bytes(32, "big")
    pad = (32 - (len(raw) % 32)) % 32
    return "0x" + (offset + length + raw + (b"\x00" * pad)).hex()


def encode_bytes32(text: str) -> str:
    raw = text.encode("utf-8")
    if len(raw) > 32:
        raise ValueError("bytes32 text too long")
    return "0x" + raw.ljust(32, b"\x00").hex()


def topic_address(address: str) -> str:
    raw = address[2:] if address.startswith("0x") else address
    return "0x" + ("00" * 12) + raw.lower()


def code_with(*selectors: str) -> str:
    parts = [b"\x60\x80\x60\x40"]
    for selector in selectors:
        hex_body = selector[2:] if selector.startswith("0x") else selector
        parts.append(b"\x63" + bytes.fromhex(hex_body))
    parts.append(b"\x00")
    return "0x" + b"".join(parts).hex()


def load_fixture(name: str) -> list:
    path = FIXTURES / name
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["responses"]
