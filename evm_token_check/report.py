"""Markdown and JSON report formatting. Facts only; no rating or verdict fields."""
from __future__ import annotations

import json

from .constants import DISCLAIMER, SELECTOR_PRESENT_NOTE, TRANSFER_SAMPLE_LABEL


def _fmt_bool(value):
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return "not available"


def _fmt_optional(value):
    if value is None or value == "":
        return "not available"
    return str(value)


def _chain_line(chain):
    reported = chain.get("reported_chain_id")
    preset = chain.get("preset")
    parts = []
    if preset:
        parts.append(str(preset))
    if reported is not None:
        parts.append("id %s" % reported)
    elif chain.get("expected_chain_id") is not None:
        parts.append("expected id %s" % chain["expected_chain_id"])
    if chain.get("mismatch"):
        parts.append("mismatch with --chain preset")
    return ", ".join(parts) if parts else "not available"


def render_markdown(report: dict) -> str:
    erc20 = report.get("erc20") or {}
    owner = report.get("owner") or {}
    bytecode = report.get("bytecode") or {}
    eip1967 = report.get("eip1967") or {}
    sample = report.get("transfer_log_sample")
    lines = [
        "# evm-token-check report",
        "",
        "- Address: `%s`" % report.get("address"),
        "- Chain: %s" % _chain_line(report.get("chain") or {}),
        "- RPC host: `%s`" % (report.get("rpc_host") or "not available"),
        "- Generated at: %s" % report.get("generated_at"),
        "",
        "> %s" % SELECTOR_PRESENT_NOTE,
        "> %s" % TRANSFER_SAMPLE_LABEL,
        "",
        "## Bytecode",
        "",
        "- Present: %s" % _fmt_bool(bytecode.get("present")),
        "- Size: %s" % (
            "%s bytes" % bytecode["size_bytes"]
            if bytecode.get("size_bytes") is not None
            else "not available"
        ),
        "",
        "## ERC-20 fields",
        "",
        "- name: %s" % _fmt_optional(erc20.get("name")),
        "- symbol: %s" % _fmt_optional(erc20.get("symbol")),
        "- decimals: %s" % _fmt_optional(erc20.get("decimals")),
        "- totalSupply (raw integer): %s" % _fmt_optional(erc20.get("total_supply")),
        "",
        "## Owner",
        "",
    ]
    if owner.get("answered"):
        lines += [
            "- owner(): `%s`" % owner.get("address"),
            "- Zero address: %s" % _fmt_bool(owner.get("is_zero_address")),
            "",
        ]
    else:
        lines += ["- owner() did not answer. See Not checked.", ""]

    lines += [
        "## EIP-1967 proxy slots",
        "",
        "- implementation: %s" % (
            "`%s`" % eip1967["implementation"] if eip1967.get("implementation") else "not set or not read"
        ),
        "- admin: %s" % (
            "`%s`" % eip1967["admin"] if eip1967.get("admin") else "not set or not read"
        ),
        "",
        "## Function selectors",
        "",
        "| Group | Signature | Selector | In bytecode | Found in |",
        "|---|---|---|---|---|",
    ]
    selectors = report.get("selectors") or []
    if selectors:
        for row in selectors:
            found = ", ".join(row.get("found_in") or []) or "—"
            lines.append(
                "| %s | `%s` | `%s` | %s | %s |"
                % (
                    row.get("group"),
                    row.get("signature"),
                    row.get("selector"),
                    _fmt_bool(row.get("present_in_bytecode")),
                    found,
                )
            )
        lines += ["", SELECTOR_PRESENT_NOTE, ""]
    else:
        lines += ["No selector scan was run. See Not checked.", ""]

    lines += ["## Transfer log sample", ""]
    if sample:
        lines += [
            sample.get("label") or TRANSFER_SAMPLE_LABEL,
            "",
            "- Blocks: %s–%s (requested window %s, used %s)"
            % (
                sample.get("from_block"),
                sample.get("to_block"),
                sample.get("window_blocks_requested"),
                sample.get("window_blocks_used"),
            ),
            "- Logs returned: %s" % sample.get("log_count"),
            "- Unique `from` addresses: %s" % sample.get("unique_from"),
            "- Unique `to` addresses: %s" % sample.get("unique_to"),
            "",
        ]
    else:
        lines += ["The Transfer log sample was not fetched. See Not checked.", ""]

    warnings = report.get("warnings") or []
    if warnings:
        lines += ["## Warnings", ""]
        for item in warnings:
            lines.append("- %s" % item)
        lines.append("")

    lines += ["## Not checked", ""]
    missing = report.get("not_checked") or []
    if missing:
        for item in missing:
            lines.append("- **%s**: %s" % (item.get("item"), item.get("reason")))
    else:
        lines.append("Nothing was added to this list for this run.")
    lines += ["", "---", "", DISCLAIMER, ""]
    return "\n".join(lines)


def render_json(report: dict) -> str:
    return json.dumps(report, indent=2, sort_keys=False) + "\n"
