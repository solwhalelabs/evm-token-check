"""Run the M1 read-only checks against a user-supplied JSON-RPC endpoint."""
from __future__ import annotations

from datetime import datetime, timezone

from . import __version__
from .abi import (
    decode_address,
    decode_string_or_bytes32,
    decode_uint,
    hex_to_bytes,
    is_zero_address,
    normalize_address,
    parse_int,
    to_quantity,
)
from .constants import (
    DEFAULT_LOG_WINDOW,
    DISCLAIMER,
    EIP1967_ADMIN_SLOT,
    EIP1967_IMPLEMENTATION_SLOT,
    SCHEMA_ID,
    SELECTOR_DECIMALS,
    SELECTOR_GROUPS,
    SELECTOR_NAME,
    SELECTOR_OWNER,
    SELECTOR_PRESENT_NOTE,
    SELECTOR_SYMBOL,
    SELECTOR_TOTAL_SUPPLY,
    TRANSFER_SAMPLE_LABEL,
    TRANSFER_TOPIC,
)
from .rpc import RpcError, redact_url


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(now: datetime) -> str:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _not_checked(items, item, reason):
    items.append({"item": item, "reason": reason})


def _as_bytes(result) -> bytes:
    if result is None:
        return b""
    if isinstance(result, bytes):
        return result
    if not isinstance(result, str):
        raise ValueError("expected hex data")
    return hex_to_bytes(result)


def _code_present(code: bytes) -> bool:
    return bool(code) and code != b"\x00"


def _storage_address(result) -> str | None:
    data = _as_bytes(result)
    if not data:
        return None
    if len(data) < 32:
        data = data.rjust(32, b"\x00")
    address = "0x" + data[12:32].hex()
    if is_zero_address(address):
        return None
    return address


def _eth_call(rpc, address: str, selector: str) -> bytes:
    result = rpc.call("eth_call", [{"to": address, "data": selector}, "latest"])
    return _as_bytes(result)


def _read_chain_id(rpc, expected_id, preset_name, warnings, not_checked):
    info = {
        "preset": preset_name,
        "expected_chain_id": expected_id,
        "reported_chain_id": None,
        "mismatch": False,
        "warning": None,
    }
    try:
        raw = rpc.call("eth_chainId", [])
        reported = parse_int(raw)
        info["reported_chain_id"] = reported
    except (RpcError, ValueError, TypeError) as exc:
        _not_checked(not_checked, "chain_id", "eth_chainId could not be read (%s)" % exc)
        return info
    if expected_id is not None and reported != expected_id:
        label = preset_name if preset_name is not None else str(expected_id)
        warning = (
            "eth_chainId reported %s, which does not match the --chain preset "
            "(%s, expected %s)." % (reported, label, expected_id)
        )
        info["mismatch"] = True
        info["warning"] = warning
        warnings.append(warning)
    return info


def _read_erc20(rpc, address, not_checked):
    fields = {
        "name": None,
        "symbol": None,
        "decimals": None,
        "total_supply": None,
    }

    def call_field(key, selector, decoder, label):
        try:
            data = _eth_call(rpc, address, selector)
            if not data:
                raise ValueError("empty result")
            fields[key] = decoder(data)
        except (RpcError, ValueError, UnicodeError) as exc:
            _not_checked(not_checked, "erc20.%s" % key, "%s could not be read (%s)" % (label, exc))

    call_field("name", SELECTOR_NAME, decode_string_or_bytes32, "name()")
    call_field("symbol", SELECTOR_SYMBOL, decode_string_or_bytes32, "symbol()")

    def decode_decimals(data):
        value = decode_uint(data)
        if value > 255:
            raise ValueError("decimals value %s does not fit in uint8" % value)
        return value

    def decode_supply(data):
        return str(decode_uint(data))

    call_field("decimals", SELECTOR_DECIMALS, decode_decimals, "decimals()")
    call_field("total_supply", SELECTOR_TOTAL_SUPPLY, decode_supply, "totalSupply()")
    return fields


def _read_owner(rpc, address, not_checked):
    try:
        data = _eth_call(rpc, address, SELECTOR_OWNER)
        if not data:
            raise ValueError("empty result")
        owner = decode_address(data)
        return {
            "answered": True,
            "address": owner,
            "is_zero_address": is_zero_address(owner),
        }
    except (RpcError, ValueError) as exc:
        _not_checked(not_checked, "owner", "owner() could not be read (%s)" % exc)
        return {"answered": False, "address": None, "is_zero_address": None}


def _read_eip1967(rpc, address, not_checked):
    slots = {"implementation": None, "admin": None}

    def read_slot(key, slot, label):
        try:
            result = rpc.call("eth_getStorageAt", [address, slot, "latest"])
            slots[key] = _storage_address(result)
        except (RpcError, ValueError) as exc:
            _not_checked(
                not_checked,
                "eip1967.%s" % key,
                "EIP-1967 %s slot could not be read (%s)" % (label, exc),
            )

    read_slot("implementation", EIP1967_IMPLEMENTATION_SLOT, "implementation")
    read_slot("admin", EIP1967_ADMIN_SLOT, "admin")
    return slots


def _get_code(rpc, address, label, not_checked):
    try:
        code = _as_bytes(rpc.call("eth_getCode", [address, "latest"]))
        return code
    except (RpcError, ValueError) as exc:
        _not_checked(not_checked, label, "eth_getCode could not be read (%s)" % exc)
        return None


def _scan_selectors(code_at_address: bytes | None, code_at_implementation: bytes | None):
    rows = []
    for group, signatures in SELECTOR_GROUPS:
        for signature, selector in signatures:
            needle = hex_to_bytes(selector)
            found_in = []
            if code_at_address and needle in code_at_address:
                found_in.append("address")
            if code_at_implementation and needle in code_at_implementation:
                found_in.append("implementation")
            rows.append({
                "group": group,
                "signature": signature,
                "selector": selector,
                "present_in_bytecode": bool(found_in),
                "found_in": found_in,
                "note": SELECTOR_PRESENT_NOTE,
            })
    return rows


def _topic_address(topic) -> str | None:
    if not topic or not isinstance(topic, str):
        return None
    try:
        data = hex_to_bytes(topic)
    except ValueError:
        return None
    if len(data) < 20:
        return None
    if len(data) < 32:
        data = data.rjust(32, b"\x00")
    return "0x" + data[-20:].hex()


def _read_transfer_sample(rpc, address, log_window, not_checked):
    if log_window < 1:
        _not_checked(not_checked, "transfer_log_sample", "log window must be at least 1 block")
        return None
    try:
        latest = parse_int(rpc.call("eth_blockNumber", []))
    except (RpcError, ValueError, TypeError) as exc:
        _not_checked(
            not_checked,
            "transfer_log_sample",
            "eth_blockNumber could not be read, so the log window was not fetched (%s)" % exc,
        )
        return None
    from_block = max(0, latest - log_window + 1)
    try:
        logs = rpc.call("eth_getLogs", [{
            "fromBlock": to_quantity(from_block),
            "toBlock": to_quantity(latest),
            "address": address,
            "topics": [TRANSFER_TOPIC],
        }])
    except (RpcError, ValueError, TypeError) as exc:
        _not_checked(
            not_checked,
            "transfer_log_sample",
            "eth_getLogs for Transfer in blocks %s–%s could not be read (%s). "
            "The endpoint may limit the block range or the number of results; "
            "try a smaller --log-window."
            % (from_block, latest, exc),
        )
        return None
    if logs is None:
        logs = []
    if not isinstance(logs, list):
        _not_checked(
            not_checked,
            "transfer_log_sample",
            "eth_getLogs returned an unexpected result",
        )
        return None
    unique_from = set()
    unique_to = set()
    for entry in logs:
        if not isinstance(entry, dict):
            continue
        topics = entry.get("topics") or []
        if len(topics) >= 3:
            src = _topic_address(topics[1])
            dst = _topic_address(topics[2])
            if src:
                unique_from.add(src)
            if dst:
                unique_to.add(dst)
    return {
        "label": TRANSFER_SAMPLE_LABEL,
        "from_block": from_block,
        "to_block": latest,
        "window_blocks_requested": log_window,
        "window_blocks_used": latest - from_block + 1 if latest >= from_block else 0,
        "log_count": len(logs),
        "unique_from": len(unique_from),
        "unique_to": len(unique_to),
    }


def inspect(
    rpc,
    address: str,
    *,
    chain_preset=None,
    expected_chain_id=None,
    log_window=DEFAULT_LOG_WINDOW,
    now=None,
):
    """Return a fact report for `address` using only read JSON-RPC methods."""
    address = normalize_address(address)
    warnings = []
    not_checked = []
    generated = now or _now()

    chain = _read_chain_id(rpc, expected_chain_id, chain_preset, warnings, not_checked)
    code = _get_code(rpc, address, "bytecode", not_checked)
    bytecode = {
        "present": None if code is None else _code_present(code),
        "size_bytes": None if code is None else (len(code) if _code_present(code) else 0),
    }

    erc20 = {"name": None, "symbol": None, "decimals": None, "total_supply": None}
    owner = {"answered": False, "address": None, "is_zero_address": None}
    eip1967 = {"implementation": None, "admin": None}
    implementation_code = None

    if bytecode["present"]:
        erc20 = _read_erc20(rpc, address, not_checked)
        owner = _read_owner(rpc, address, not_checked)
        eip1967 = _read_eip1967(rpc, address, not_checked)
        if eip1967.get("implementation"):
            implementation_code = _get_code(
                rpc, eip1967["implementation"], "eip1967.implementation_code", not_checked,
            )
    elif bytecode["present"] is False:
        for item, reason in (
            ("erc20", "no bytecode at this address"),
            ("owner", "no bytecode at this address"),
            ("eip1967", "no bytecode at this address"),
            ("selectors", "no bytecode at this address"),
        ):
            _not_checked(not_checked, item, reason)
    else:
        for item in ("erc20", "owner", "eip1967", "selectors"):
            _not_checked(not_checked, item, "bytecode could not be read")

    if bytecode["present"]:
        selectors = _scan_selectors(code, implementation_code)
    else:
        selectors = []

    transfer_log_sample = _read_transfer_sample(rpc, address, log_window, not_checked)

    return {
        "schema": SCHEMA_ID,
        "tool": "evm-token-check",
        "tool_version": __version__,
        "generated_at": _iso(generated),
        "rpc_host": redact_url(getattr(rpc, "url", "")),
        "chain": chain,
        "address": address,
        "bytecode": bytecode,
        "erc20": erc20,
        "owner": owner,
        "eip1967": eip1967,
        "selectors": selectors,
        "transfer_log_sample": transfer_log_sample,
        "warnings": warnings,
        "not_checked": not_checked,
        "notes": [DISCLAIMER],
    }

