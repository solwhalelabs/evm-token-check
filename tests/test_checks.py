import json
from datetime import datetime, timezone

from evm_token_check.checks import inspect
from evm_token_check.constants import (
    EIP1967_ADMIN_SLOT,
    EIP1967_IMPLEMENTATION_SLOT,
    SELECTOR_DECIMALS,
    SELECTOR_NAME,
    SELECTOR_OWNER,
    SELECTOR_PRESENT_NOTE,
    SELECTOR_SYMBOL,
    SELECTOR_TOTAL_SUPPLY,
    TRANSFER_SAMPLE_LABEL,
    TRANSFER_TOPIC,
    ZERO_ADDRESS,
)
from evm_token_check.report import render_json, render_markdown
from evm_token_check.rpc import RpcError

from .base import (
    ADMIN,
    IMPLEMENTATION,
    OWNER,
    RECIPIENT,
    SENDER,
    TOKEN,
    ZERO,
    NoNetworkTestCase,
    ScriptedRpc,
    code_with,
    encode_address,
    encode_bytes32,
    encode_string,
    encode_uint,
    load_fixture,
    topic_address,
)

NOW = datetime(2026, 12, 1, 17, 0, 0, tzinfo=timezone.utc)

MINT_SEL = "0x40c10f19"
PAUSE_SEL = "0x8456cb59"
BLACKLIST_SEL = "0xf9f92be4"


def _call(selector, result, to=TOKEN):
    return {
        "method": "eth_call",
        "params": [{"to": to, "data": selector}, "latest"],
        "result": result,
    }


def _code(result, address=TOKEN):
    return {"method": "eth_getCode", "params": [address, "latest"], "result": result}


def _storage(slot, result, address=TOKEN):
    return {"method": "eth_getStorageAt", "params": [address, slot, "latest"], "result": result}


def _erc20_calls():
    return [
        _call(SELECTOR_NAME, encode_string("USD Coin")),
        _call(SELECTOR_SYMBOL, encode_string("USDC")),
        _call(SELECTOR_DECIMALS, encode_uint(6)),
        _call(SELECTOR_TOTAL_SUPPLY, encode_uint(1_000_000_000_000)),
        _call(SELECTOR_OWNER, encode_address(OWNER)),
        _storage(EIP1967_IMPLEMENTATION_SLOT, encode_uint(0)),
        _storage(EIP1967_ADMIN_SLOT, encode_uint(0)),
    ]


def _logs(entries, from_block, to_block, address=TOKEN):
    return {
        "method": "eth_getLogs",
        "params": [{
            "fromBlock": hex(from_block),
            "toBlock": hex(to_block),
            "address": address,
            "topics": [TRANSFER_TOPIC],
        }],
        "result": entries,
    }


def _transfer(frm, to, value, block):
    return {
        "address": TOKEN,
        "topics": [TRANSFER_TOPIC, topic_address(frm), topic_address(to)],
        "data": encode_uint(value),
        "blockNumber": hex(block),
    }


def _base_responses(code=None, latest=20_000, transfers=None, chain="0x1"):
    if code is None:
        code = code_with(MINT_SEL)
    if transfers is None:
        transfers = [_transfer(SENDER, RECIPIENT, 10, latest)]
    from_block = max(0, latest - 2000 + 1)
    return (
        [{"method": "eth_chainId", "params": [], "result": chain}, _code(code)]
        + _erc20_calls()
        + [
            {"method": "eth_blockNumber", "params": [], "result": hex(latest)},
            _logs(transfers, from_block, latest),
        ]
    )


class InspectTests(NoNetworkTestCase):
    def test_erc20_fields_and_owner(self):
        report = inspect(ScriptedRpc(_base_responses()), TOKEN, now=NOW, expected_chain_id=1, chain_preset="ethereum")
        self.assertTrue(report["bytecode"]["present"])
        self.assertGreater(report["bytecode"]["size_bytes"], 0)
        self.assertEqual(report["erc20"]["name"], "USD Coin")
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertEqual(report["erc20"]["decimals"], 6)
        self.assertEqual(report["erc20"]["total_supply"], "1000000000000")
        self.assertTrue(report["owner"]["answered"])
        self.assertEqual(report["owner"]["address"], OWNER)
        self.assertFalse(report["owner"]["is_zero_address"])
        self.assertEqual(report["chain"]["reported_chain_id"], 1)
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["generated_at"], "2026-12-01T17:00:00Z")
        self.assertEqual(report["address"], TOKEN)
        self.assertEqual(report["rpc_host"], "https://rpc.test.example")

    def test_bytes32_name_and_symbol(self):
        responses = _base_responses()
        for item in responses:
            if item.get("method") == "eth_call" and item["params"][0]["data"] == SELECTOR_NAME:
                item["result"] = encode_bytes32("MKR")
            if item.get("method") == "eth_call" and item["params"][0]["data"] == SELECTOR_SYMBOL:
                item["result"] = encode_bytes32("MKR")
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertEqual(report["erc20"]["name"], "MKR")
        self.assertEqual(report["erc20"]["symbol"], "MKR")

    def test_eoa_has_no_bytecode(self):
        latest = 100
        responses = [
            {"method": "eth_chainId", "params": [], "result": "0x1"},
            _code("0x"),
            {"method": "eth_blockNumber", "params": [], "result": hex(latest)},
            _logs([], max(0, latest - 2000 + 1), latest),
        ]
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertFalse(report["bytecode"]["present"])
        self.assertEqual(report["bytecode"]["size_bytes"], 0)
        items = {row["item"] for row in report["not_checked"]}
        self.assertIn("erc20", items)
        self.assertIn("owner", items)
        self.assertIn("eip1967", items)
        self.assertIn("selectors", items)
        self.assertEqual(report["selectors"], [])
        self.assertFalse(report["owner"]["answered"])

    def test_zero_owner(self):
        responses = _base_responses()
        for item in responses:
            if item.get("method") == "eth_call" and item["params"][0]["data"] == SELECTOR_OWNER:
                item["result"] = encode_address(ZERO)
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertTrue(report["owner"]["answered"])
        self.assertEqual(report["owner"]["address"], ZERO_ADDRESS)
        self.assertTrue(report["owner"]["is_zero_address"])

    def test_owner_revert_goes_to_not_checked(self):
        responses = _base_responses()
        for item in responses:
            if item.get("method") == "eth_call" and item["params"][0]["data"] == SELECTOR_OWNER:
                item.pop("result", None)
                item["error"] = {"code": 3, "message": "execution reverted"}
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertFalse(report["owner"]["answered"])
        self.assertIsNone(report["owner"]["is_zero_address"])
        reasons = [row for row in report["not_checked"] if row["item"] == "owner"]
        self.assertEqual(len(reasons), 1)
        self.assertIn("reverted", reasons[0]["reason"])

    def test_eip1967_slots_set_and_implementation_selectors(self):
        proxy_code = "0x60806040"  # no mint selector in the proxy itself
        impl_code = code_with(MINT_SEL, PAUSE_SEL, BLACKLIST_SEL)
        latest = 5000
        transfers = [_transfer(SENDER, RECIPIENT, 1, latest)]
        from_block = max(0, latest - 2000 + 1)
        responses = [
            {"method": "eth_chainId", "params": [], "result": "0x1"},
            _code(proxy_code),
            _call(SELECTOR_NAME, encode_string("USD Coin")),
            _call(SELECTOR_SYMBOL, encode_string("USDC")),
            _call(SELECTOR_DECIMALS, encode_uint(6)),
            _call(SELECTOR_TOTAL_SUPPLY, encode_uint(1)),
            _call(SELECTOR_OWNER, encode_address(OWNER)),
            _storage(EIP1967_IMPLEMENTATION_SLOT, encode_address(IMPLEMENTATION)),
            _storage(EIP1967_ADMIN_SLOT, encode_address(ADMIN)),
            _code(impl_code, IMPLEMENTATION),
            {"method": "eth_blockNumber", "params": [], "result": hex(latest)},
            _logs(transfers, from_block, latest),
        ]
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertEqual(report["eip1967"]["implementation"], IMPLEMENTATION)
        self.assertEqual(report["eip1967"]["admin"], ADMIN)
        mint = next(row for row in report["selectors"] if row["signature"] == "mint(address,uint256)")
        self.assertTrue(mint["present_in_bytecode"])
        self.assertEqual(mint["found_in"], ["implementation"])
        self.assertEqual(mint["note"], SELECTOR_PRESENT_NOTE)
        pause = next(row for row in report["selectors"] if row["signature"] == "pause()")
        self.assertTrue(pause["present_in_bytecode"])
        self.assertIn("implementation", pause["found_in"])

    def test_selector_in_address_bytecode(self):
        report = inspect(ScriptedRpc(_base_responses(code=code_with(MINT_SEL))), TOKEN, now=NOW)
        mint = next(row for row in report["selectors"] if row["selector"] == MINT_SEL)
        self.assertTrue(mint["present_in_bytecode"])
        self.assertEqual(mint["found_in"], ["address"])
        pause = next(row for row in report["selectors"] if row["selector"] == PAUSE_SEL)
        self.assertFalse(pause["present_in_bytecode"])
        self.assertEqual(pause["found_in"], [])
        self.assertEqual(pause["note"], SELECTOR_PRESENT_NOTE)

    def test_transfer_log_sample_is_labelled(self):
        latest = 10_000
        transfers = [
            _transfer(SENDER, RECIPIENT, 5, latest),
            _transfer(SENDER, OWNER, 7, latest - 1),
            _transfer(RECIPIENT, ADMIN, 1, latest - 2),
        ]
        report = inspect(
            ScriptedRpc(_base_responses(latest=latest, transfers=transfers)),
            TOKEN,
            now=NOW,
            log_window=2000,
        )
        sample = report["transfer_log_sample"]
        self.assertEqual(sample["label"], TRANSFER_SAMPLE_LABEL)
        self.assertEqual(sample["from_block"], latest - 2000 + 1)
        self.assertEqual(sample["to_block"], latest)
        self.assertEqual(sample["window_blocks_requested"], 2000)
        self.assertEqual(sample["window_blocks_used"], 2000)
        self.assertEqual(sample["log_count"], 3)
        self.assertEqual(sample["unique_from"], 2)
        self.assertEqual(sample["unique_to"], 3)
        self.assertIn("not a complete holder set", sample["label"].lower())

    def test_transfer_log_failure_is_not_checked(self):
        responses = [
            {"method": "eth_chainId", "params": [], "result": "0x1"},
            _code(code_with()),
            *_erc20_calls(),
            {"method": "eth_blockNumber", "params": [], "result": "0x100"},
            {
                "method": "eth_getLogs",
                "error": {"code": -32005, "message": "query exceeds limit"},
            },
        ]
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertIsNone(report["transfer_log_sample"])
        items = [row["item"] for row in report["not_checked"]]
        self.assertIn("transfer_log_sample", items)

    def test_transfer_log_rpc_error_suggests_smaller_window_in_both_formats(self):
        responses = _base_responses(latest=256)
        responses[-1]["error"] = RpcError("HTTP 403 from RPC")
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        reason = (
            "eth_getLogs for Transfer in blocks 0–256 could not be read (HTTP 403 from RPC). "
            "The endpoint may limit the block range or the number of results; "
            "try a smaller --log-window."
        )
        row = next(row for row in json.loads(render_json(report))["not_checked"]
                   if row["item"] == "transfer_log_sample")
        self.assertEqual(row["reason"], reason)
        self.assertIn(reason, render_markdown(report))

    def test_block_number_failure_does_not_suggest_smaller_log_window(self):
        responses = _base_responses()[:-1]
        responses[-1]["error"] = RpcError("HTTP 403 from RPC")
        rpc = ScriptedRpc(responses)
        report = inspect(rpc, TOKEN, now=NOW)
        row = next(row for row in report["not_checked"] if row["item"] == "transfer_log_sample")
        self.assertEqual(row["reason"], "eth_blockNumber could not be read, so the log window was not fetched (HTTP 403 from RPC)")
        self.assertNotIn("eth_getLogs", [method for method, _ in rpc.calls])

    def test_chain_mismatch_warning(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x38")),
            TOKEN,
            now=NOW,
            chain_preset="ethereum",
            expected_chain_id=1,
        )
        self.assertEqual(report["chain"]["reported_chain_id"], 56)
        self.assertTrue(report["chain"]["mismatch"])
        self.assertIn("does not match", report["chain"]["warning"])
        self.assertEqual(report["warnings"], [report["chain"]["warning"]])

    def test_bsc_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x38")),
            TOKEN,
            now=NOW,
            chain_preset="bsc",
            expected_chain_id=56,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "bsc")
        self.assertEqual(report["warnings"], [])

    def test_flow_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x2eb")),
            TOKEN,
            now=NOW,
            chain_preset="flow",
            expected_chain_id=747,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "flow")
        self.assertEqual(report["chain"]["reported_chain_id"], 747)
        self.assertEqual(report["warnings"], [])

    def test_flow_testnet_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x221")),
            TOKEN,
            now=NOW,
            chain_preset="flow-testnet",
            expected_chain_id=545,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "flow-testnet")
        self.assertEqual(report["chain"]["reported_chain_id"], 545)
        self.assertEqual(report["warnings"], [])

    def test_avalanche_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0xa86a")),
            TOKEN,
            now=NOW,
            chain_preset="avalanche",
            expected_chain_id=43114,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "avalanche")
        self.assertEqual(report["chain"]["reported_chain_id"], 43114)
        self.assertEqual(report["warnings"], [])

    def test_avalanche_fuji_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0xa869")),
            TOKEN,
            now=NOW,
            chain_preset="avalanche-fuji",
            expected_chain_id=43113,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "avalanche-fuji")
        self.assertEqual(report["chain"]["reported_chain_id"], 43113)
        self.assertEqual(report["warnings"], [])

    def test_taiko_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x28c58")),
            TOKEN,
            now=NOW,
            chain_preset="taiko",
            expected_chain_id=167000,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "taiko")
        self.assertEqual(report["chain"]["reported_chain_id"], 167000)
        self.assertEqual(report["warnings"], [])

    def test_sonic_preset_matches(self):
        report = inspect(
            ScriptedRpc(_base_responses(chain="0x92")),
            TOKEN,
            now=NOW,
            chain_preset="sonic",
            expected_chain_id=146,
        )
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["preset"], "sonic")
        self.assertEqual(report["chain"]["reported_chain_id"], 146)
        self.assertEqual(report["warnings"], [])

    def test_any_chain_without_preset(self):
        report = inspect(ScriptedRpc(_base_responses(chain="0x89")), TOKEN, now=NOW)
        self.assertEqual(report["chain"]["reported_chain_id"], 137)
        self.assertIsNone(report["chain"]["preset"])
        self.assertFalse(report["chain"]["mismatch"])

    def test_decimals_out_of_range_is_not_checked(self):
        responses = _base_responses()
        for item in responses:
            if item.get("method") == "eth_call" and item["params"][0]["data"] == SELECTOR_DECIMALS:
                item["result"] = encode_uint(300)
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertIsNone(report["erc20"]["decimals"])
        items = [row["item"] for row in report["not_checked"]]
        self.assertIn("erc20.decimals", items)

    def test_empty_eth_call_is_not_checked(self):
        responses = _base_responses()
        for item in responses:
            if item.get("method") == "eth_call" and item["params"][0]["data"] == SELECTOR_NAME:
                item["result"] = "0x"
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW)
        self.assertIsNone(report["erc20"]["name"])
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        items = [row["item"] for row in report["not_checked"]]
        self.assertIn("erc20.name", items)

    def test_log_window_clamps_at_genesis(self):
        latest = 10
        transfers = [_transfer(SENDER, RECIPIENT, 1, latest)]
        responses = _base_responses(latest=latest, transfers=transfers)
        report = inspect(ScriptedRpc(responses), TOKEN, now=NOW, log_window=2000)
        sample = report["transfer_log_sample"]
        self.assertEqual(sample["from_block"], 0)
        self.assertEqual(sample["to_block"], 10)
        self.assertEqual(sample["window_blocks_used"], 11)

    def test_recorded_fixture(self):
        report = inspect(ScriptedRpc(load_fixture("erc20_sample.json")), TOKEN, now=NOW, expected_chain_id=1, chain_preset="ethereum")
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])

    def test_recorded_flow_fixture(self):
        report = inspect(
            ScriptedRpc(load_fixture("flow_erc20_sample.json")),
            TOKEN,
            now=NOW,
            expected_chain_id=747,
            chain_preset="flow",
        )
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["reported_chain_id"], 747)
        self.assertEqual(report["chain"]["preset"], "flow")

    def test_recorded_flow_testnet_fixture(self):
        report = inspect(
            ScriptedRpc(load_fixture("flow_testnet_erc20_sample.json")),
            TOKEN,
            now=NOW,
            expected_chain_id=545,
            chain_preset="flow-testnet",
        )
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["reported_chain_id"], 545)
        self.assertEqual(report["chain"]["preset"], "flow-testnet")

    def test_recorded_avalanche_fixture(self):
        report = inspect(
            ScriptedRpc(load_fixture("avalanche_erc20_sample.json")),
            TOKEN,
            now=NOW,
            expected_chain_id=43114,
            chain_preset="avalanche",
        )
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["reported_chain_id"], 43114)
        self.assertEqual(report["chain"]["preset"], "avalanche")

    def test_recorded_avalanche_fuji_fixture(self):
        report = inspect(
            ScriptedRpc(load_fixture("avalanche_fuji_erc20_sample.json")),
            TOKEN,
            now=NOW,
            expected_chain_id=43113,
            chain_preset="avalanche-fuji",
        )
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["reported_chain_id"], 43113)
        self.assertEqual(report["chain"]["preset"], "avalanche-fuji")

    def test_recorded_taiko_fixture(self):
        report = inspect(
            ScriptedRpc(load_fixture("taiko_erc20_sample.json")),
            TOKEN,
            now=NOW,
            expected_chain_id=167000,
            chain_preset="taiko",
        )
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["reported_chain_id"], 167000)
        self.assertEqual(report["chain"]["preset"], "taiko")

    def test_recorded_sonic_fixture(self):
        report = inspect(
            ScriptedRpc(load_fixture("sonic_erc20_sample.json")),
            TOKEN,
            now=NOW,
            expected_chain_id=146,
            chain_preset="sonic",
        )
        self.assertEqual(report["erc20"]["symbol"], "USDC")
        self.assertTrue(report["bytecode"]["present"])
        self.assertFalse(report["chain"]["mismatch"])
        self.assertEqual(report["chain"]["reported_chain_id"], 146)
        self.assertEqual(report["chain"]["preset"], "sonic")

    def test_no_forbidden_methods_are_issued(self):
        rpc = ScriptedRpc(_base_responses())
        inspect(rpc, TOKEN, now=NOW)
        methods = {name for name, _params in rpc.calls}
        self.assertTrue(methods <= {
            "eth_chainId", "eth_getCode", "eth_call", "eth_getStorageAt",
            "eth_blockNumber", "eth_getLogs",
        })

    def test_scripted_rpc_refuses_writes(self):
        rpc = ScriptedRpc([])
        with self.assertRaises(RpcError):
            rpc.call("eth_sendTransaction", [])
