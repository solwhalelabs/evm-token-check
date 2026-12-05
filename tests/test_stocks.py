"""Offline tests for the Base stock-token report. No network is used.

stocks_recorded.json was recorded from a live read-only run (see its
"comment"). Other inputs below are small hand-written records that exercise
paths the live data did not have at recording time (paused features,
supply mismatch, pagination).
"""
import io
import json
from datetime import datetime, timedelta, timezone
from unittest import mock

from evm_token_check import stocks
from evm_token_check.cli import main, stock_main

from .base import FIXTURES, NoNetworkTestCase, ScriptedRpc, encode_uint

REC = json.loads((FIXTURES / "stocks_recorded.json").read_text(encoding="utf-8"))
REC_NOW = datetime.fromisoformat(REC["recorded_at"].replace("Z", "+00:00"))
AAPL = "0xb200000000000000000000c2e324d24d7eecd1fb"


def recorded_api(url):
    pages = REC["api_pages"]
    for page in pages:
        if page["url"].split("&page_token=")[0].split("?")[0] == url.split("?")[0]:
            return page["response"]
    raise AssertionError("no recorded page for %s" % url)


def recorded_rpc():
    return ScriptedRpc(REC["rpc_responses"], url="https://mainnet.base.org")


def run_stock(argv, rpc=None, api_get=recorded_api, now=REC_NOW):
    out, err = io.StringIO(), io.StringIO()
    code = stock_main(argv, rpc=rpc, api_get=api_get, now=now, stdout=out, stderr=err, environ={})
    return code, out.getvalue(), err.getvalue()


def array_word(values):
    head = (32).to_bytes(32, "big") + len(values).to_bytes(32, "big")
    return "0x" + (head + b"".join(v.to_bytes(32, "big") for v in values)).hex()


def onchain_responses(address, supply_raw, decimals=8, mult_wad=10 ** 18, paused=()):
    def call(selector, result):
        return {"method": "eth_call", "params": [{"to": address, "data": selector}, "latest"],
                "result": result}
    return [
        {"method": "eth_chainId", "params": [], "result": "0x2105"},
        call(stocks.SELECTOR_DECIMALS, encode_uint(decimals)),
        call(stocks.SELECTOR_TOTAL_SUPPLY, encode_uint(supply_raw)),
        call(stocks.SELECTOR_MULTIPLIER, encode_uint(mult_wad)),
        call(stocks.SELECTOR_PAUSED_FEATURES, array_word(list(paused))),
    ]


SYNTH = {
    "contract_address": "0x1111111111111111111111111111111111111111",
    "symbol": "TESTc", "name": "Test record", "decimals": 8,
    "total_supply": 10.5, "multiplier": 1, "paused_features": [1, 2],
    "nav_price": 100.0, "nav_price_updated_at": "2026-12-05T20:00:00Z",
}
SYNTH_NOW = datetime(2026, 12, 5, 21, 0, 0, tzinfo=timezone.utc)


class RecordedRunTests(NoNetworkTestCase):
    def test_recorded_report(self):
        records, pages = stocks.fetch_all(recorded_api)
        self.assertEqual(pages, 1)
        report = stocks.build_report(records, ["AAPLc", "SNDKc", "PMc", "NVDAc"], REC_NOW,
                                     rpc=recorded_rpc(), pages=pages)
        self.assertEqual(report["rpc"]["chain_id"], 8453)
        self.assertEqual(report["not_found"], [])
        by = {t["symbol"]: t for t in report["tokens"]}
        for sym in ("AAPLc", "SNDKc", "PMc", "NVDAc"):
            tok = by[sym]
            self.assertTrue(tok["supply"]["matches_api"], sym)
            self.assertTrue(tok["multiplier"]["matches_api"], sym)
            self.assertTrue(tok["paused_features"]["matches_api"], sym)
            self.assertEqual(tok["paused_features"]["onchain"], [])
        self.assertEqual(by["SNDKc"]["multiplier"]["api"], 8)
        self.assertEqual(by["SNDKc"]["multiplier"]["onchain"], 8.0)
        self.assertAlmostEqual(by["SNDKc"]["supply"]["api_shares_equivalent"],
                               by["SNDKc"]["supply"]["api_token_units"] * 8, places=6)
        self.assertEqual(by["PMc"]["nav"]["status"], "no NAV data")
        self.assertEqual(by["AAPLc"]["nav"]["status"], "older than threshold")
        self.assertEqual(by["SNDKc"]["nav"]["status"], "within threshold")

    def test_threshold_changes_status(self):
        records, _ = stocks.fetch_all(recorded_api)
        report = stocks.build_report(records, ["AAPLc"], REC_NOW, nav_max_age_hours=48)
        self.assertEqual(report["tokens"][0]["nav"]["status"], "within threshold")
        self.assertEqual(report["tokens"][0]["nav"]["updated_at"], "2026-12-04T18:49:11Z")

    def test_lookup_by_address_any_case(self):
        records, _ = stocks.fetch_all(recorded_api)
        self.assertEqual(stocks.find_records(records, AAPL.upper().replace("0X", "0x"))[0]["symbol"], "AAPLc")
        self.assertEqual(stocks.find_records(records, "aaplc")[0]["symbol"], "AAPLc")

    def test_without_rpc_is_api_only(self):
        records, _ = stocks.fetch_all(recorded_api)
        report = stocks.build_report(records, ["AAPLc"], REC_NOW)
        self.assertIsNone(report["tokens"][0]["supply"]["matches_api"])
        self.assertIn("no --rpc-url", report["not_checked"][0]["reason"])

    def test_cli_text(self):
        code, out, err = run_stock(["AAPLc", "SNDKc", "PMc", "NVDAc"], rpc=recorded_rpc())
        self.assertEqual(code, 0, err)
        self.assertIn("# Stock-token report (Base)", out)
        self.assertIn("Not investment advice.", out)
        self.assertIn("## SNDKc", out)
        self.assertIn("| Multiplier (token units x multiplier = shares) | 8 | 8.0 | yes |", out)
        self.assertIn("no NAV data", out)
        self.assertIn(stocks.API_DOCS, out)

    def test_cli_json(self):
        code, out, _ = run_stock(["AAPLc", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["schema"], stocks.STOCK_SCHEMA_ID)
        self.assertEqual(data["tokens"][0]["symbol"], "AAPLc")
        self.assertEqual(data["nav_max_age_hours"], 24.0)

    def test_cli_all_summary(self):
        code, out, _ = run_stock(["--all", "--json"])
        self.assertEqual(code, 0)
        summary = json.loads(out)["summary"]
        self.assertEqual(summary["tokens"], 5)
        self.assertIn("SNDKc", summary["multiplier_adjusted"])
        self.assertNotIn("TSLAc", summary["multiplier_adjusted"])
        code, out, _ = run_stock(["--all"])
        self.assertIn("- Paused features listed: 0\n", out)
        self.assertIn("- Multiplier not 1.0: 4 (AAPLc, NVDAc, PMc, SNDKc)", out)

    def test_dispatch_from_main(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(stocks, "http_get_json", side_effect=lambda u, timeout=20: recorded_api(u)):
            code = main(["stock-report", "TSLAc"], stdout=out, stderr=err, environ={})
        self.assertEqual(code, 0, err.getvalue())
        self.assertIn("## TSLAc", out.getvalue())

    def test_not_found_exit_1(self):
        code, _out, err = run_stock(["NOPEc"])
        self.assertEqual(code, 1)
        self.assertIn("NOPEc not found", err)

    def test_no_tokens_exit_2(self):
        code, _out, err = run_stock([])
        self.assertEqual(code, 2)
        self.assertIn("--all", err)


class SyntheticTests(NoNetworkTestCase):
    def test_paused_features_named(self):
        tok = stocks.token_report(SYNTH, SYNTH_NOW, 24.0)
        self.assertEqual(tok["paused_features"]["api_names"], ["MINT", "BURN"])
        self.assertTrue(any("MINT, BURN" in f for f in tok["flags"]))
        self.assertEqual(tok["nav"]["status"], "within threshold")
        self.assertEqual(tok["nav"]["age_hours"], 1.0)

    def test_onchain_mismatches_flagged(self):
        addr = SYNTH["contract_address"]
        rpc = ScriptedRpc(onchain_responses(addr, supply_raw=11 * 10 ** 8,
                                            mult_wad=2 * 10 ** 18, paused=[0]))
        report = stocks.build_report([SYNTH], ["TESTc"], SYNTH_NOW, rpc=rpc)
        tok = report["tokens"][0]
        self.assertFalse(tok["supply"]["matches_api"])
        self.assertAlmostEqual(tok["supply"]["difference_token_units"], 0.5)
        self.assertFalse(tok["multiplier"]["matches_api"])
        self.assertEqual(tok["paused_features"]["onchain_names"], ["TRANSFER"])
        self.assertFalse(tok["paused_features"]["matches_api"])
        self.assertEqual(len(tok["flags"]), 4)

    def test_onchain_match(self):
        addr = SYNTH["contract_address"]
        rpc = ScriptedRpc(onchain_responses(addr, supply_raw=1050000000, paused=[1, 2]))
        tok = stocks.build_report([SYNTH], ["TESTc"], SYNTH_NOW, rpc=rpc)["tokens"][0]
        self.assertTrue(tok["supply"]["matches_api"])
        self.assertTrue(tok["multiplier"]["matches_api"])
        self.assertTrue(tok["paused_features"]["matches_api"])

    def test_wrong_chain_skips_onchain(self):
        rpc = ScriptedRpc([{"method": "eth_chainId", "params": [], "result": "0x1"}])
        report = stocks.build_report([SYNTH], ["TESTc"], SYNTH_NOW, rpc=rpc)
        self.assertIn("not Base", report["not_checked"][0]["reason"])
        self.assertIsNone(report["tokens"][0]["supply"]["onchain_token_units"])
        self.assertEqual([c[0] for c in rpc.calls], ["eth_chainId"])

    def test_omitted_fields_use_documented_defaults(self):
        rec = {"contract_address": SYNTH["contract_address"], "symbol": "ZEROc",
               "decimals": 8, "multiplier": 1}
        tok = stocks.token_report(rec, SYNTH_NOW, 24.0)
        self.assertEqual(tok["supply"]["api_token_units"], 0.0)
        self.assertEqual(tok["paused_features"]["api"], [])
        self.assertEqual(tok["nav"]["status"], "no NAV data")

    def test_stale_and_future_nav(self):
        old = dict(SYNTH, nav_price_updated_at=(SYNTH_NOW - timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        self.assertEqual(stocks.token_report(old, SYNTH_NOW, 24.0)["nav"]["status"], "older than threshold")
        new = dict(SYNTH, nav_price_updated_at="2026-12-06T00:00:00Z")
        self.assertEqual(stocks.token_report(new, SYNTH_NOW, 24.0)["nav"]["status"], "timestamp in the future")

    def test_pagination_follows_token(self):
        seen = []

        def get(url):
            seen.append(url)
            if "page_token" not in url:
                return {"tokens": [SYNTH], "next_page_token": "abc"}
            return {"tokens": [dict(SYNTH, symbol="TEST2c")]}
        records, pages = stocks.fetch_all(get)
        self.assertEqual(pages, 2)
        self.assertEqual([r["symbol"] for r in records], ["TESTc", "TEST2c"])
        self.assertIn("page_token=abc", seen[1])
        self.assertIn("page_size=500", seen[1])

    def test_pagination_cap(self):
        with self.assertRaises(stocks.ApiError):
            stocks.fetch_all(lambda u: {"tokens": [], "next_page_token": "x"}, max_pages=3)

    def test_only_documented_fields_kept(self):
        records, _ = stocks.fetch_all(lambda u: {"tokens": [dict(SYNTH, extra="x", description="d")]})
        self.assertNotIn("extra", records[0])
        self.assertNotIn("description", records[0])

    def test_api_url_allow_list(self):
        for bad in ("http://api.coinbase.com/v1/tokenized-stocks",
                    "https://example.com/v1/tokenized-stocks",
                    "https://api.coinbase.com/other"):
            with self.assertRaises(stocks.ApiError):
                stocks.http_get_json(bad, opener=lambda *a, **k: None)

    def test_http_get_uses_get_only(self):
        seen = {}

        class Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b'{"tokens": []}'

        def opener(req, timeout):
            seen["method"] = req.get_method()
            seen["data"] = req.data
            return Resp()
        self.assertEqual(stocks.http_get_json(stocks.page_url(), opener=opener), {"tokens": []})
        self.assertEqual(seen, {"method": "GET", "data": None})

    def test_uint_array_decode(self):
        from evm_token_check.abi import hex_to_bytes
        self.assertEqual(stocks.decode_uint_array(hex_to_bytes(array_word([0, 3]))), [0, 3])
        with self.assertRaises(ValueError):
            stocks.decode_uint_array(b"\x00" * 10)


class HardeningTests(NoNetworkTestCase):
    def test_render_escapes_control_characters(self):
        rec = dict(SYNTH, symbol="EVILc", name="Evil\x1b]0;x\x07Inc\nInjected|line")
        report = stocks.build_report([rec], ["EVILc"], SYNTH_NOW)
        text = stocks.render_text(report)
        self.assertNotIn("\x1b", text)
        self.assertNotIn("\x07", text)
        heading = [ln for ln in text.splitlines() if ln.startswith("## EVILc")]
        self.assertEqual(len(heading), 1)
        self.assertIn("\\x1b", heading[0])
        self.assertIn("\\x07", heading[0])
        self.assertIn("\\x0a", heading[0])
        self.assertIn("\\|", heading[0])
        self.assertNotIn("Injected|line", text)
        self.assertFalse(any(ln.startswith("Injected") for ln in text.splitlines()))

    def test_not_found_warning_is_escaped(self):
        code, _out, err = run_stock(["Evil\x1b]0;x\x07\nfoo"])
        self.assertEqual(code, 1)
        self.assertNotIn("\x1b", err)
        self.assertNotIn("\x07", err)
        self.assertIn("\\x1b", err)
        self.assertIn("\\x07", err)
        self.assertIn("\\x0a", err)

    def test_paused_features_string_ints(self):
        rec = dict(SYNTH, paused_features=["1", "2"])
        addr = rec["contract_address"]
        rpc = ScriptedRpc(onchain_responses(addr, supply_raw=1050000000, paused=[1, 2]))
        tok = stocks.build_report([rec], ["TESTc"], SYNTH_NOW, rpc=rpc)["tokens"][0]
        self.assertEqual(tok["paused_features"]["api"], [1, 2])
        self.assertEqual(tok["paused_features"]["api_names"], ["MINT", "BURN"])
        self.assertTrue(tok["paused_features"]["matches_api"])
        self.assertTrue(any("MINT, BURN" in f for f in tok["flags"]))

    def test_paused_features_unreadable_flagged(self):
        rec = dict(SYNTH, paused_features=["nope"])
        addr = rec["contract_address"]
        rpc = ScriptedRpc(onchain_responses(addr, supply_raw=1050000000, paused=[1]))
        tok = stocks.build_report([rec], ["TESTc"], SYNTH_NOW, rpc=rpc)["tokens"][0]
        self.assertIsNone(tok["paused_features"]["matches_api"])
        self.assertTrue(any("paused_features in API record not readable" in f for f in tok["flags"]))

    def test_bad_numbers_flagged(self):
        rec = dict(SYNTH, total_supply="not-a-number", multiplier="??")
        tok = stocks.token_report(rec, SYNTH_NOW, 24.0)
        self.assertIsNone(tok["supply"]["api_token_units"])
        self.assertIsNone(tok["supply"]["api_shares_equivalent"])
        self.assertFalse(tok["multiplier"]["adjusted"])
        flags = " ".join(tok["flags"])
        self.assertIn("total_supply in API record not readable", flags)
        self.assertIn("multiplier in API record not readable", flags)
        stocks.render_text(stocks.build_report([rec], ["TESTc"], SYNTH_NOW))

    def test_missing_contract_address_skipped(self):
        rec = {"symbol": "TESTc", "name": "Test record", "decimals": 8, "multiplier": 1}
        report = stocks.build_report([rec], ["TESTc"], SYNTH_NOW)
        self.assertEqual(report["tokens"], [])
        self.assertEqual(report["not_found"], [])
        self.assertTrue(any("no contract_address" in i["reason"] for i in report["not_checked"]))

    def test_redirects_refused(self):
        handler = stocks.NoRedirectHandler()
        req = __import__("urllib.request").request.Request(stocks.API_URL)
        with self.assertRaises(stocks.ApiError) as ctx:
            handler.redirect_request(req, None, 302, "Found", {}, "https://example.com/other")
        self.assertIn("redirect", str(ctx.exception).lower())
