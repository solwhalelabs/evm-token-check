import io
import json
import tempfile
from pathlib import Path

from evm_token_check import __version__
from evm_token_check.checks import inspect
from evm_token_check.cli import main, parse_chain
from evm_token_check.constants import DISCLAIMER, SELECTOR_PRESENT_NOTE, TRANSFER_SAMPLE_LABEL
from evm_token_check.report import render_json, render_markdown

from .base import TOKEN, NoNetworkTestCase, ScriptedRpc
from .test_checks import NOW, _base_responses


class ParseChainTests(NoNetworkTestCase):
    def test_presets(self):
        self.assertEqual(parse_chain("ethereum"), ("ethereum", 1))
        self.assertEqual(parse_chain("ETHEREUM"), ("ethereum", 1))
        self.assertEqual(parse_chain("bsc"), ("bsc", 56))
        self.assertEqual(parse_chain("flow"), ("flow", 747))
        self.assertEqual(parse_chain("FLOW"), ("flow", 747))
        self.assertEqual(parse_chain("flow-testnet"), ("flow-testnet", 545))
        self.assertEqual(parse_chain("FLOW-TESTNET"), ("flow-testnet", 545))
        self.assertEqual(parse_chain("avalanche"), ("avalanche", 43114))
        self.assertEqual(parse_chain("AVALANCHE"), ("avalanche", 43114))
        self.assertEqual(parse_chain("avalanche-fuji"), ("avalanche-fuji", 43113))
        self.assertEqual(parse_chain("AVALANCHE-FUJI"), ("avalanche-fuji", 43113))
        self.assertEqual(parse_chain("taiko"), ("taiko", 167000))
        self.assertEqual(parse_chain("TAIKO"), ("taiko", 167000))
        self.assertEqual(parse_chain("sonic"), ("sonic", 146))
        self.assertEqual(parse_chain("SONIC"), ("sonic", 146))
        self.assertEqual(parse_chain("cronos"), ("cronos", 25))
        self.assertEqual(parse_chain("CRONOS"), ("cronos", 25))
        self.assertEqual(parse_chain("cronos-testnet"), ("cronos-testnet", 338))
        self.assertEqual(parse_chain("CRONOS-TESTNET"), ("cronos-testnet", 338))

    def test_numeric(self):
        self.assertEqual(parse_chain("137"), (None, 137))
        self.assertEqual(parse_chain("0x89"), (None, 137))

    def test_unknown(self):
        import argparse
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_chain("solana")


class ReportTests(NoNetworkTestCase):
    def _report(self, **kwargs):
        return inspect(ScriptedRpc(_base_responses()), TOKEN, now=NOW, **kwargs)

    def test_markdown_sections(self):
        text = render_markdown(self._report(chain_preset="ethereum", expected_chain_id=1))
        for heading in (
            "# evm-token-check report",
            "## Bytecode",
            "## ERC-20 fields",
            "## Owner",
            "## EIP-1967 proxy slots",
            "## Function selectors",
            "## Transfer log sample",
            "## Not checked",
        ):
            self.assertIn(heading, text)
        self.assertIn(SELECTOR_PRESENT_NOTE, text)
        self.assertIn(TRANSFER_SAMPLE_LABEL, text)
        self.assertIn(DISCLAIMER, text)
        self.assertIn(TOKEN, text)
        self.assertIn("USD Coin", text)
        self.assertTrue(text.endswith("\n") or DISCLAIMER in text.split("---")[-1])

    def test_json_has_no_verdict_or_rating_field(self):
        raw = render_json(self._report())
        data = json.loads(raw)
        self.assertEqual(data["schema"], "evm-token-check/1")
        self.assertNotIn("verdict", data)
        self.assertNotIn("rating", data)
        self.assertNotIn("score", data)
        blob = raw.lower()
        for banned in ("verdict", "rating", "score", "safe", "unsafe"):
            self.assertNotIn('"%s"' % banned, blob)

    def test_chain_mismatch_section(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x38")),
            TOKEN,
            now=NOW,
            chain_preset="ethereum",
            expected_chain_id=1,
        )
        text = render_markdown(report)
        self.assertIn("## Warnings", text)
        self.assertIn("does not match", text)


class CliTests(NoNetworkTestCase):
    def _run(self, argv, rpc=None, environ=None):
        stdout = io.StringIO()
        stderr = io.StringIO()
        code = main(
            argv=argv,
            rpc=rpc if rpc is not None else ScriptedRpc(_base_responses()),
            stdout=stdout,
            stderr=stderr,
            environ=environ if environ is not None else {},
        )
        return code, stdout.getvalue(), stderr.getvalue()

    def test_requires_rpc_url(self):
        code, _out, err = self._run([TOKEN], environ={})
        self.assertEqual(code, 2)
        self.assertIn("EVM_TOKEN_CHECK_RPC_URL", err)

    def test_rpc_url_flag(self):
        code, out, err = self._run(
            [TOKEN, "--rpc-url", "https://rpc.test.example"],
            environ={},
        )
        self.assertEqual(code, 0)
        self.assertIn("evm-token-check report", out)
        self.assertEqual(err, "")

    def test_rpc_url_from_env(self):
        code, out, _err = self._run(
            [TOKEN],
            environ={"EVM_TOKEN_CHECK_RPC_URL": "https://rpc.test.example"},
        )
        self.assertEqual(code, 0)
        self.assertIn("USD Coin", out)

    def test_flag_overrides_env(self):
        rpc = ScriptedRpc(_base_responses(), url="https://flag.example")
        code, out, _err = self._run(
            [TOKEN, "--rpc-url", "https://flag.example"],
            rpc=rpc,
            environ={"EVM_TOKEN_CHECK_RPC_URL": "https://env.example"},
        )
        self.assertEqual(code, 0)
        self.assertIn("https://flag.example", out)

    def test_json_output(self):
        code, out, _err = self._run(
            [TOKEN, "--json", "--rpc-url", "https://rpc.test.example"],
        )
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["erc20"]["symbol"], "USDC")
        self.assertEqual(data["tool_version"], __version__)

    def test_out_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.md"
            code, out, _err = self._run(
                [TOKEN, "--rpc-url", "https://rpc.test.example", "--out", str(path)],
            )
            self.assertEqual(code, 0)
            self.assertEqual(out, "")
            text = path.read_text(encoding="utf-8")
            self.assertIn("USD Coin", text)

    def test_bad_address(self):
        code, _out, err = self._run(
            ["not-an-address", "--rpc-url", "https://rpc.test.example"],
        )
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_chain_mismatch_warns_on_stderr_exit_zero(self):
        rpc = ScriptedRpc(_base_responses(chain="0x38"))
        code, out, err = self._run(
            [TOKEN, "--chain", "ethereum", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertIn("warning:", err)
        self.assertIn("does not match", err)
        self.assertIn("## Warnings", out)

    def test_chain_bsc_and_numeric(self):
        rpc = ScriptedRpc(_base_responses(chain="0x38"))
        code, _out, err = self._run(
            [TOKEN, "--chain", "bsc", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")

        rpc = ScriptedRpc(_base_responses(chain="0x89"))
        code, out, err = self._run(
            [TOKEN, "--chain", "137", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 137", out)

    def test_chain_flow_and_flow_testnet(self):
        rpc = ScriptedRpc(_base_responses(chain="0x2eb"))
        code, out, err = self._run(
            [TOKEN, "--chain", "flow", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 747", out)

        rpc = ScriptedRpc(_base_responses(chain="0x221"))
        code, out, err = self._run(
            [TOKEN, "--chain", "flow-testnet", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 545", out)

    def test_chain_avalanche_and_avalanche_fuji(self):
        rpc = ScriptedRpc(_base_responses(chain="0xa86a"))
        code, out, err = self._run(
            [TOKEN, "--chain", "avalanche", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 43114", out)

        rpc = ScriptedRpc(_base_responses(chain="0xa869"))
        code, out, err = self._run(
            [TOKEN, "--chain", "avalanche-fuji", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 43113", out)

    def test_chain_taiko(self):
        rpc = ScriptedRpc(_base_responses(chain="0x28c58"))
        code, out, err = self._run(
            [TOKEN, "--chain", "taiko", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 167000", out)

    def test_chain_sonic(self):
        rpc = ScriptedRpc(_base_responses(chain="0x92"))
        code, out, err = self._run(
            [TOKEN, "--chain", "sonic", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 146", out)

    def test_chain_cronos_and_cronos_testnet(self):
        rpc = ScriptedRpc(_base_responses(chain="0x19"))
        code, out, err = self._run(
            [TOKEN, "--chain", "cronos", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 25", out)

        rpc = ScriptedRpc(_base_responses(chain="0x152"))
        code, out, err = self._run(
            [TOKEN, "--chain", "cronos-testnet", "--rpc-url", "https://rpc.test.example"],
            rpc=rpc,
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("id 338", out)

    def test_unknown_chain_exits_2(self):
        code, _out, err = self._run(
            [TOKEN, "--chain", "solana", "--rpc-url", "https://rpc.test.example"],
        )
        self.assertEqual(code, 2)
        self.assertTrue(err)

    def test_log_window_bounds(self):
        code, _out, err = self._run(
            [TOKEN, "--rpc-url", "https://rpc.test.example", "--log-window", "0"],
        )
        self.assertEqual(code, 2)
        self.assertIn("log-window", err)

    def test_version(self):
        # argparse --version raises SystemExit; main catches it.
        code, out, err = self._run(["--version"], environ={"EVM_TOKEN_CHECK_RPC_URL": "https://rpc.test.example"})
        # --version exits before address is required... actually address is positional required
        # so --version should still work because argparse handles it first.
        self.assertEqual(code, 0)
        self.assertIn("evm-token-check %s" % __version__, out + err)

    def test_missing_address_exits_2(self):
        code, _out, err = self._run(["--rpc-url", "https://rpc.test.example"])
        self.assertEqual(code, 2)
        self.assertTrue(err)
