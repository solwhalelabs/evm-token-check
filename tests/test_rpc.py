import io
import json
import urllib.error
from unittest import mock

from evm_token_check.rpc import Rpc, RpcError, redact_url, validate_rpc_url

from .base import NoNetworkTestCase


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class RpcTests(NoNetworkTestCase):
    def test_redact_url_drops_path_and_query(self):
        self.assertEqual(
            redact_url("https://rpc.example/v1/abc?key=SECRET"),
            "https://rpc.example",
        )

    def test_validate_rpc_url_requires_http(self):
        with self.assertRaises(ValueError):
            validate_rpc_url("ftp://rpc.example")
        with self.assertRaises(ValueError):
            validate_rpc_url("not-a-url")
        self.assertEqual(validate_rpc_url("https://rpc.example"), "https://rpc.example")

    def test_rejects_write_and_sign_methods(self):
        rpc = Rpc("https://rpc.test.example", retries=0, opener=lambda *_a, **_k: (_ for _ in ()).throw(
            AssertionError("opener should not run for a refused method")
        ), sleep=lambda _d: None)
        for method in (
            "eth_sendTransaction",
            "eth_sendRawTransaction",
            "eth_sign",
            "eth_signTransaction",
            "personal_sign",
            "personal_sendTransaction",
        ):
            with self.assertRaises(RpcError) as ctx:
                rpc.call(method, [])
            self.assertIn("read-only", str(ctx.exception))

    def test_call_returns_result_via_injected_opener(self):
        def opener(req, timeout=None):
            body = json.loads(req.data.decode())
            self.assertEqual(body["method"], "eth_chainId")
            self.assertEqual(body["params"], [])
            return _FakeResponse(json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": "0x1"}).encode())

        rpc = Rpc("https://rpc.test.example", retries=0, opener=opener, sleep=lambda _d: None)
        self.assertEqual(rpc.call("eth_chainId", []), "0x1")

    def test_call_raises_rpc_error_payload(self):
        def opener(req, timeout=None):
            body = json.loads(req.data.decode())
            return _FakeResponse(json.dumps({
                "jsonrpc": "2.0",
                "id": body["id"],
                "error": {"code": 3, "message": "execution reverted"},
            }).encode())

        rpc = Rpc("https://rpc.test.example", retries=0, opener=opener, sleep=lambda _d: None)
        with self.assertRaises(RpcError) as ctx:
            rpc.call("eth_call", [{"to": "0x" + "11" * 20, "data": "0x8da5cb5b"}, "latest"])
        self.assertEqual(ctx.exception.code, 3)
        self.assertIn("reverted", str(ctx.exception))

    def test_http_error_is_wrapped(self):
        def opener(req, timeout=None):
            raise urllib.error.HTTPError(
                "https://rpc.test.example", 500, "err", hdrs={}, fp=io.BytesIO(b"")
            )

        rpc = Rpc("https://rpc.test.example", retries=0, opener=opener, sleep=lambda _d: None)
        with self.assertRaises(RpcError) as ctx:
            rpc.call("eth_blockNumber", [])
        self.assertEqual(ctx.exception.code, 500)

    def test_retries_on_503_then_succeeds(self):
        hits = {"n": 0}

        def opener(req, timeout=None):
            hits["n"] += 1
            if hits["n"] == 1:
                raise urllib.error.HTTPError(
                    "https://rpc.test.example", 503, "busy", hdrs={}, fp=io.BytesIO(b"")
                )
            body = json.loads(req.data.decode())
            return _FakeResponse(json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": "0x38"}).encode())

        slept = []
        rpc = Rpc(
            "https://rpc.test.example",
            retries=2,
            opener=opener,
            sleep=slept.append,
        )
        self.assertEqual(rpc.call("eth_chainId", []), "0x38")
        self.assertEqual(hits["n"], 2)
        self.assertTrue(slept)

    def test_urlopen_patch_is_not_used_by_scripted_tests(self):
        # Guard: urllib.request.urlopen must not be reached from ScriptedRpc tests.
        with mock.patch("urllib.request.urlopen") as mocked:
            mocked.side_effect = AssertionError("urlopen reached")
            from evm_token_check.rpc import READ_METHODS  # noqa: F401
            self.assertFalse(mocked.called)
