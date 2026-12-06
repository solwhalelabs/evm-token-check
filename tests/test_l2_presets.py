"""Offline tests for the Base, Arbitrum, Optimism, Robinhood Chain and Cronos presets.

Each fixture was recorded from a live read-only run against a real contract
(see the fixture's "comment" field). Request headers are not stored.
"""
import io
import json
from datetime import datetime, timezone

from evm_token_check.checks import inspect
from evm_token_check.cli import main, parse_chain
from evm_token_check.constants import CHAIN_INFO, CHAIN_PRESETS

from .base import FIXTURES, NoNetworkTestCase, ScriptedRpc, load_fixture

NOW = datetime(2026, 12, 5, 21, 0, 0, tzinfo=timezone.utc)

# preset -> (chain id, recorded fixture, expected symbol)
L2_PRESETS = {
    "base": (8453, "base_recorded.json", "WETH"),
    "base-sepolia": (84532, "base_sepolia_recorded.json", "WETH"),
    "arbitrum": (42161, "arbitrum_recorded.json", "USDC"),
    "arbitrum-sepolia": (421614, "arbitrum_sepolia_recorded.json", "USDC"),
    "optimism": (10, "optimism_recorded.json", "WETH"),
    "optimism-sepolia": (11155420, "optimism_sepolia_recorded.json", "WETH"),
    "robinhood": (4663, "robinhood_recorded.json", "WETH"),
    "robinhood-testnet": (46630, "robinhood_testnet_recorded.json", "WETH"),
    "cronos": (25, "cronos_recorded.json", "WCRO"),
    "cronos-testnet": (338, "cronos_testnet_recorded.json", "WCRO"),
}


def _fixture_address(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))["address"]


class L2PresetTests(NoNetworkTestCase):
    def test_preset_ids(self):
        for name, (chain_id, _f, _s) in L2_PRESETS.items():
            self.assertEqual(CHAIN_PRESETS[name], chain_id)
            self.assertEqual(parse_chain(name), (name, chain_id))
            self.assertEqual(parse_chain(name.upper()), (name, chain_id))

    def test_chain_info_complete(self):
        for name in L2_PRESETS:
            info = CHAIN_INFO[name]
            for key in ("network", "rpc", "explorer", "source"):
                self.assertTrue(info[key], (name, key))
            self.assertTrue(info["rpc"].startswith("https://"))
            self.assertTrue(info["explorer"].startswith("https://"))

    def test_recorded_fixtures_replay(self):
        for name, (chain_id, fixture, symbol) in L2_PRESETS.items():
            with self.subTest(preset=name):
                report = inspect(
                    ScriptedRpc(load_fixture(fixture)),
                    _fixture_address(fixture),
                    now=NOW,
                    chain_preset=name,
                    expected_chain_id=chain_id,
                    log_window=1,
                )
                self.assertEqual(report["chain"]["reported_chain_id"], chain_id)
                self.assertFalse(report["chain"]["mismatch"])
                self.assertEqual(report["chain"]["preset"], name)
                self.assertTrue(report["bytecode"]["present"])
                self.assertEqual(report["erc20"]["symbol"], symbol)
                self.assertEqual(report["warnings"], [])

    def test_wrong_chain_is_warned(self):
        # Base fixture replayed while expecting Robinhood Chain.
        report = inspect(
            ScriptedRpc(load_fixture("base_recorded.json")),
            _fixture_address("base_recorded.json"),
            now=NOW,
            chain_preset="robinhood",
            expected_chain_id=4663,
            log_window=1,
        )
        self.assertTrue(report["chain"]["mismatch"])
        self.assertTrue(report["warnings"])

    def test_cli_with_each_preset(self):
        for name, (chain_id, fixture, _s) in L2_PRESETS.items():
            with self.subTest(preset=name):
                out, err = io.StringIO(), io.StringIO()
                code = main(
                    argv=[_fixture_address(fixture), "--chain", name,
                          "--rpc-url", CHAIN_INFO[name]["rpc"], "--log-window", "1"],
                    rpc=ScriptedRpc(load_fixture(fixture)),
                    stdout=out, stderr=err, environ={},
                )
                self.assertEqual(code, 0, err.getvalue())
                self.assertIn("id %s" % chain_id, out.getvalue())

    def test_list_chains(self):
        out, err = io.StringIO(), io.StringIO()
        code = main(argv=["--list-chains"], stdout=out, stderr=err, environ={})
        self.assertEqual(code, 0)
        text = out.getvalue()
        for name, (chain_id, _f, _s) in L2_PRESETS.items():
            self.assertIn("%s\t%s\t" % (name, chain_id), text)
        self.assertIn("https://rpc.mainnet.chain.robinhood.com", text)

    def test_missing_address_exits_2(self):
        out, err = io.StringIO(), io.StringIO()
        code = main(argv=["--chain", "base"], stdout=out, stderr=err, environ={})
        self.assertEqual(code, 2)
        self.assertIn("address is required", err.getvalue())
