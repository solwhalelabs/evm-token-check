"""Read-only stock-token report for Coinbase-issued tokenized stocks on Base.

Data sources (both read-only, no key):
- Base Tokenized Stocks API, GET https://api.coinbase.com/v1/tokenized-stocks
  (docs: https://docs.base.org/sdks/tokenized-stocks/api-reference/list-tokenized-stocks)
- Optional Base JSON-RPC eth_call reads of totalSupply(), decimals(),
  multiplier() and pausedFeatures() on the token contract
  (interfaces: https://github.com/base/base-std/tree/main/src/interfaces).

Only documented API fields are used. Nothing here signs, sends, connects a
wallet or routes orders.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from . import __version__
from .abi import decode_uint, hex_to_bytes, normalize_address
from .rpc import RpcError, redact_url

API_URL = "https://api.coinbase.com/v1/tokenized-stocks"
API_DOCS = "https://docs.base.org/sdks/tokenized-stocks/api-reference/list-tokenized-stocks"
API_HOST = "api.coinbase.com"
API_PATH = "/v1/tokenized-stocks"
BASE_CHAIN_ID = 8453
MAX_PAGES = 20
PAGE_SIZE = 500
DEFAULT_NAV_MAX_AGE_HOURS = 24.0

# Documented fields of v1TokenizedEquityToken that this report reads.
# description and icon_url are documented too but are not used.
API_FIELDS = (
    "contract_address", "symbol", "name", "decimals", "total_supply", "isin",
    "adgm_isin", "multiplier", "paused_features", "nav_price",
    "nav_price_updated_at", "first_mint_date",
)

# B20 PausableFeature enum ordinals (IB20.sol / Roles and Pause spec).
PAUSABLE_FEATURES = {0: "TRANSFER", 1: "MINT", 2: "BURN", 3: "SEIZE"}

SELECTOR_TOTAL_SUPPLY = "0x18160ddd"    # totalSupply()
SELECTOR_DECIMALS = "0x313ce567"        # decimals()
SELECTOR_MULTIPLIER = "0x1b3ed722"      # multiplier()  (IB20Asset, WAD-scaled)
SELECTOR_PAUSED_FEATURES = "0xde9997e3"  # pausedFeatures()  (IB20)
WAD = 10 ** 18

STOCK_SCHEMA_ID = "evm-token-check/stock-report/1"

NOT_ADVICE = (
    "Not investment advice. This is a data and risk-check report built from "
    "reference data at one moment in time. It does not suggest buying, "
    "selling or holding any token, and it does not place or route orders."
)


class ApiError(Exception):
    pass

_CTRL = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\u202a-\u202e\u2066-\u2069]")


def _esc(value):
    """Replace control and bidi characters, and escape '|' for Markdown tables."""
    return _CTRL.sub(
        lambda m: "\\x%02x" % ord(m.group()) if ord(m.group()) < 256 else "\\u%04x" % ord(m.group()),
        str(value),
    ).replace("|", "\\|")


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ApiError("refusing HTTP redirect from the Tokenized Stocks API")


def _default_opener():
    return urllib.request.build_opener(NoRedirectHandler()).open


def _as_float(value):
    if isinstance(value, bool) or value is None or value == "":
        raise ValueError("not a number")
    return float(value)


def _to_int_list(values):
    out = []
    for v in values or []:
        if isinstance(v, bool):
            raise ValueError("bool is not an integer")
        out.append(int(v))
    return out


def _validate_api_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname != API_HOST or parts.path != API_PATH:
        raise ApiError("refusing to fetch a URL other than %s" % API_URL)
    return url


def http_get_json(url: str, timeout: float = 20.0, opener=None):
    """GET one API page. Only the documented endpoint is allowed."""
    _validate_api_url(url)
    req = urllib.request.Request(url, method="GET", headers={
        "Accept": "application/json",
        "User-Agent": "evm-token-check/%s" % __version__,
    })
    opener = opener or _default_opener()
    try:
        with opener(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        raise ApiError("HTTP %s from the Tokenized Stocks API" % exc.code) from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise ApiError("Tokenized Stocks API request failed: %s" % type(exc).__name__) from exc


def page_url(page_token=None, page_size=PAGE_SIZE) -> str:
    query = {"page_size": str(page_size)}
    if page_token:
        query["page_token"] = page_token
    return API_URL + "?" + urllib.parse.urlencode(query)


def fetch_all(get=http_get_json, page_size=PAGE_SIZE, max_pages=MAX_PAGES):
    """Follow next_page_token until it is omitted. Returns (records, pages)."""
    records, token, pages = [], None, 0
    while True:
        if pages >= max_pages:
            raise ApiError("more than %s pages; stopping" % max_pages)
        data = get(page_url(token, page_size))
        pages += 1
        if not isinstance(data, dict):
            raise ApiError("unexpected API response")
        for item in data.get("tokens") or []:
            if isinstance(item, dict):
                records.append({k: item[k] for k in API_FIELDS if k in item})
        token = data.get("next_page_token")
        if not token:
            return records, pages


def find_records(records, query: str):
    text = (query or "").strip()
    if text.lower().startswith("0x") and len(text) == 42:
        addr = normalize_address(text)
        return [r for r in records if (r.get("contract_address") or "").lower() == addr]
    return [r for r in records if (r.get("symbol") or "").lower() == text.lower()]


def _parse_time(value):
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    try:
        when = datetime.fromisoformat(text)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def _iso(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _close(a: float, b: float, rel=1e-9, abs_tol=1e-9) -> bool:
    return abs(a - b) <= max(abs_tol, rel * max(abs(a), abs(b)))


def _eth_call(rpc, address, selector) -> bytes:
    return hex_to_bytes(rpc.call("eth_call", [{"to": address, "data": selector}, "latest"]) or "0x")


def decode_uint_array(data: bytes):
    if len(data) < 64:
        raise ValueError("array return is too short")
    offset = int.from_bytes(data[0:32], "big")
    length = int.from_bytes(data[offset:offset + 32], "big")
    if length > 256 or offset + 32 + 32 * length > len(data):
        raise ValueError("array return is malformed")
    start = offset + 32
    return [int.from_bytes(data[start + 32 * i:start + 32 * (i + 1)], "big") for i in range(length)]


def feature_names(values):
    return [PAUSABLE_FEATURES.get(v, "unknown(%s)" % v) for v in values]


def read_onchain(rpc, address, not_checked):
    """Read-only eth_call reads. Each failure goes to not_checked."""
    out = {}

    def read(key, selector, decode, label):
        try:
            out[key] = decode(_eth_call(rpc, address, selector))
        except (RpcError, ValueError) as exc:
            not_checked.append({"item": label, "reason": str(exc)[:200]})

    read("decimals", SELECTOR_DECIMALS, decode_uint, "on-chain decimals()")
    read("total_supply_raw", SELECTOR_TOTAL_SUPPLY, decode_uint, "on-chain totalSupply()")
    read("multiplier_wad", SELECTOR_MULTIPLIER, decode_uint, "on-chain multiplier()")
    read("paused_features", SELECTOR_PAUSED_FEATURES, decode_uint_array, "on-chain pausedFeatures()")
    return out


def token_report(record, now, nav_max_age_hours, onchain=None):
    """Build the per-token report from one API record and optional on-chain reads."""
    flags = []
    decimals = record.get("decimals")
    # Docs: default-valued scalars and empty arrays can be omitted.
    raw_supply = record.get("total_supply", 0)
    api_supply = 0.0
    if raw_supply not in (None, ""):
        try:
            api_supply = _as_float(raw_supply)
        except (TypeError, ValueError):
            api_supply = None
            flags.append("total_supply in API record not readable")

    api_mult = record.get("multiplier")
    api_mult_f = None
    if api_mult is None or api_mult == "":
        flags.append("multiplier missing from API record")
    else:
        try:
            api_mult_f = _as_float(api_mult)
        except (TypeError, ValueError):
            flags.append("multiplier in API record not readable")

    raw_paused = list(record.get("paused_features") or [])
    paused_ok = True
    try:
        api_paused = _to_int_list(raw_paused)
    except (TypeError, ValueError):
        api_paused = raw_paused
        paused_ok = False
        flags.append("paused_features in API record not readable")

    multiplier = {
        "api": api_mult,
        "adjusted": (api_mult_f is not None and not _close(api_mult_f, 1.0)),
        "onchain": None,
        "matches_api": None,
    }
    if api_mult_f is not None and multiplier["adjusted"]:
        flags.append("multiplier is %s: token units are not 1:1 with shares" % api_mult)

    paused = {
        "api": api_paused,
        "api_names": feature_names(api_paused) if paused_ok else [str(v) for v in api_paused],
        "onchain": None,
        "onchain_names": None,
        "matches_api": None,
    }
    if paused_ok and api_paused:
        flags.append("paused on token contract (API): %s" % ", ".join(paused["api_names"]))

    nav_time = _parse_time(record.get("nav_price_updated_at"))
    nav = {
        "price": record.get("nav_price"),
        "updated_at": _iso(nav_time) if nav_time else None,
        "age_hours": None,
        "max_age_hours": nav_max_age_hours,
        "status": None,
    }
    if record.get("nav_price") is None or nav_time is None:
        nav["status"] = "no NAV data"
        flags.append("no NAV data in API record (do not treat as a usable price)")
    else:
        age = (now - nav_time).total_seconds() / 3600.0
        nav["age_hours"] = round(age, 2)
        if age > nav_max_age_hours:
            nav["status"] = "older than threshold"
            flags.append("NAV is %.1f h old (threshold %s h)" % (age, nav_max_age_hours))
        elif age < 0:
            nav["status"] = "timestamp in the future"
            flags.append("NAV timestamp is after report time")
        else:
            nav["status"] = "within threshold"

    supply = {
        "api_token_units": api_supply,
        "api_shares_equivalent": (
            round(api_supply * api_mult_f, 8)
            if api_supply is not None and api_mult_f is not None else None),
        "onchain_raw": None,
        "onchain_token_units": None,
        "difference_token_units": None,
        "matches_api": None,
    }

    if onchain is not None:
        dec = onchain.get("decimals")
        if dec is not None and decimals is not None and dec != decimals:
            flags.append("on-chain decimals %s differ from API decimals %s" % (dec, decimals))
        raw = onchain.get("total_supply_raw")
        if raw is not None and dec is not None and api_supply is not None:
            units = raw / (10 ** dec)
            supply["onchain_raw"] = str(raw)
            supply["onchain_token_units"] = units
            supply["difference_token_units"] = units - api_supply
            supply["matches_api"] = _close(units, api_supply, rel=1e-9, abs_tol=10 ** -dec)
            if not supply["matches_api"]:
                flags.append("on-chain totalSupply differs from API total_supply by %s token units"
                             % (units - api_supply))
        wad = onchain.get("multiplier_wad")
        if wad is not None:
            multiplier["onchain"] = wad / WAD
            if api_mult_f is not None:
                multiplier["matches_api"] = _close(wad / WAD, api_mult_f, rel=1e-12)
                if not multiplier["matches_api"]:
                    flags.append("on-chain multiplier %s differs from API %s" % (wad / WAD, api_mult))
        values = onchain.get("paused_features")
        if values is not None:
            paused["onchain"] = values
            paused["onchain_names"] = feature_names(values)
            if paused_ok:
                paused["matches_api"] = sorted(values) == sorted(api_paused)
                if not paused["matches_api"]:
                    flags.append("on-chain pausedFeatures %s differ from API %s"
                                 % (paused["onchain_names"], paused["api_names"]))

    return {
        "symbol": record.get("symbol"),
        "name": record.get("name"),
        "contract_address": record.get("contract_address"),
        "decimals": decimals,
        "isin": record.get("isin"),
        "adgm_isin": record.get("adgm_isin"),
        "first_mint_date": record.get("first_mint_date"),
        "multiplier": multiplier,
        "paused_features": paused,
        "nav": nav,
        "supply": supply,
        "flags": flags,
    }


def summarize(records, now, nav_max_age_hours):
    rows = [token_report(r, now, nav_max_age_hours) for r in records]
    return {
        "tokens": len(rows),
        "with_supply": sum(1 for r in rows if (r["supply"]["api_token_units"] or 0) > 0),
        "multiplier_adjusted": sorted(r["symbol"] for r in rows if r["multiplier"]["adjusted"]),
        "with_paused_features": sorted(r["symbol"] for r in rows if r["paused_features"]["api"]),
        "with_nav": sum(1 for r in rows if r["nav"]["status"] != "no NAV data"),
        "nav_older_than_threshold": sorted(
            r["symbol"] for r in rows if r["nav"]["status"] == "older than threshold"),
    }


def build_report(records, queries, now, nav_max_age_hours=DEFAULT_NAV_MAX_AGE_HOURS,
                 rpc=None, pages=None, include_summary=False):
    not_checked, tokens, missing = [], [], []
    rpc_info = None
    use_rpc = rpc is not None
    if use_rpc:
        rpc_info = {"host": redact_url(getattr(rpc, "url", "") or ""), "chain_id": None}
        try:
            cid = int(rpc.call("eth_chainId", []), 16)
            rpc_info["chain_id"] = cid
            if cid != BASE_CHAIN_ID:
                not_checked.append({"item": "on-chain reads",
                                    "reason": "RPC reports chain id %s, not Base (8453)" % cid})
                use_rpc = False
        except (RpcError, ValueError, TypeError) as exc:
            not_checked.append({"item": "on-chain reads", "reason": "eth_chainId failed: %s" % exc})
            use_rpc = False
    else:
        not_checked.append({"item": "on-chain reads",
                            "reason": "no --rpc-url given; API values only"})

    for query in queries:
        found = find_records(records, query)
        if not found:
            missing.append(query)
            continue
        for record in found:
            addr = record.get("contract_address")
            if not addr:
                not_checked.append({
                    "item": record.get("symbol") or query,
                    "reason": "API record has no contract_address",
                })
                continue
            onchain = None
            if use_rpc:
                local = []
                onchain = read_onchain(rpc, normalize_address(addr), local)
                for item in local:
                    item["item"] = "%s %s" % (record.get("symbol"), item["item"])
                not_checked.extend(local)
            try:
                tokens.append(token_report(record, now, nav_max_age_hours, onchain))
            except (TypeError, ValueError) as exc:
                not_checked.append({
                    "item": record.get("symbol") or query,
                    "reason": "API record not readable: %s" % exc,
                })

    report = {
        "schema": STOCK_SCHEMA_ID,
        "generated_at": _iso(now),
        "source": {"api": API_URL, "docs": API_DOCS, "pages": pages, "records": len(records)},
        "rpc": rpc_info,
        "nav_max_age_hours": nav_max_age_hours,
        "tokens": tokens,
        "not_found": missing,
        "not_checked": not_checked,
        "note": NOT_ADVICE,
    }
    if include_summary:
        report["summary"] = summarize(records, now, nav_max_age_hours)
    return report


def _fmt(value, missing="not in API record"):
    if value is None or value == "":
        return missing
    return _esc(value)


def _yes_no(value):
    return {True: "yes", False: "no"}.get(value, "not checked")


def render_text(report) -> str:
    src = report["source"]
    lines = [
        "# Stock-token report (Base)",
        "",
        "- Generated at: %s" % report["generated_at"],
        "- API: %s (%s records, %s page(s))" % (src["api"], src["records"], src["pages"]),
        "- Docs: %s" % src["docs"],
        "- RPC: %s" % (
            "%s, chain id %s" % (report["rpc"]["host"], report["rpc"]["chain_id"])
            if report.get("rpc") else "not used"),
        "- NAV age threshold: %s hours" % report["nav_max_age_hours"],
        "",
        "> %s" % report["note"],
        "",
    ]
    def _names(items):
        return "%s (%s)" % (len(items), ", ".join(_esc(i) for i in items)) if items else "0"

    summary = report.get("summary")
    if summary:
        lines += [
            "## All tokens in the API",
            "",
            "- Records: %s (with non-zero supply: %s)" % (summary["tokens"], summary["with_supply"]),
            "- Multiplier not 1.0: %s" % _names(summary["multiplier_adjusted"]),
            "- Paused features listed: %s" % _names(summary["with_paused_features"]),
            "- With NAV data: %s; NAV older than threshold: %s" % (
                summary["with_nav"], _names(summary["nav_older_than_threshold"])),
            "",
        ]
    for tok in report["tokens"]:
        m, p, n, s = tok["multiplier"], tok["paused_features"], tok["nav"], tok["supply"]
        lines += [
            "## %s: %s" % (_esc(tok["symbol"]), _esc(tok["name"])),
            "",
            "- Contract: `%s` (decimals %s)" % (_esc(tok["contract_address"]), _fmt(tok["decimals"])),
            "- ISIN: %s; ADGM ISIN: %s; first mint: %s" % (
                _fmt(tok["isin"]), _fmt(tok["adgm_isin"]), _fmt(tok["first_mint_date"])),
            "",
            "| Check | API | On-chain | Match |",
            "|---|---|---|---|",
            "| Multiplier (token units x multiplier = shares) | %s | %s | %s |" % (
                _fmt(m["api"]), _fmt(m["onchain"], "not checked"), _yes_no(m["matches_api"])),
            "| Paused features | %s | %s | %s |" % (
                ", ".join(_esc(n) for n in p["api_names"]) or "none",
                "not checked" if p["onchain"] is None else (", ".join(_esc(n) for n in p["onchain_names"]) or "none"),
                _yes_no(p["matches_api"])),
            "| Total supply (token units) | %s | %s | %s |" % (
                _fmt(s["api_token_units"]), _fmt(s["onchain_token_units"], "not checked"),
                _yes_no(s["matches_api"])),
            "| Shares equivalent (API supply x multiplier) | %s | | |" % _fmt(s["api_shares_equivalent"]),
            "| NAV/reference value | %s | | |" % _fmt(n["price"]),
            "| NAV updated at | %s | | |" % _fmt(n["updated_at"]),
            "| NAV age | %s | | %s |" % (
                _esc("%s h" % n["age_hours"]) if n["age_hours"] is not None else "n/a",
                _esc(n["status"])),
            "",
            "Flags: %s" % ("; ".join(_esc(f) for f in tok["flags"]) if tok["flags"] else "none"),
            "",
        ]
    if report["not_found"]:
        lines += ["## Not found in the API", ""] + ["- %s" % _esc(q) for q in report["not_found"]] + [""]
    if report["not_checked"]:
        lines += ["## Not checked", ""] + [
            "- %s: %s" % (_esc(i["item"]), _esc(i["reason"])) for i in report["not_checked"]] + [""]
    lines += [
        "NAV is a Chainlink-based reference value, not a live bid/ask or execution price. "
        "Feeds hold their last value outside market hours, so weekend ages are often large.",
    ]
    return "\n".join(lines) + "\n"


def render_json(report) -> str:
    return json.dumps(report, indent=2, sort_keys=True) + "\n"
