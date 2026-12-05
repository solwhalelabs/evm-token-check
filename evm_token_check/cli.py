"""Command-line entry point for evm-token-check."""
from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .abi import normalize_address
from .checks import inspect
from .constants import (
    CHAIN_INFO,
    CHAIN_PRESETS,
    DEFAULT_LOG_WINDOW,
    DEFAULT_TIMEOUT,
    ENV_RPC_URL,
    MAX_LOG_WINDOW,
)
from .report import render_json, render_markdown
from .rpc import Rpc, RpcError, validate_rpc_url


def parse_chain(value: str):
    """Return (preset_name_or_none, expected_chain_id)."""
    text = (value or "").strip().lower()
    if text in CHAIN_PRESETS:
        return text, CHAIN_PRESETS[text]
    if text.startswith("0x"):
        try:
            return None, int(text, 16)
        except ValueError as exc:
            raise argparse.ArgumentTypeError("unknown --chain value: %s" % value) from exc
    if text.isdigit():
        return None, int(text, 10)
    raise argparse.ArgumentTypeError(
        "unknown --chain value %r (use %s, or a numeric chain id)"
        % (value, ", ".join(CHAIN_PRESETS))
    )


def render_chain_list() -> str:
    lines = ["preset\tchain id\tnetwork\trpc host (no key)\texplorer"]
    for name, chain_id in CHAIN_PRESETS.items():
        info = CHAIN_INFO.get(name) or {}
        lines.append("\t".join([
            name,
            str(chain_id),
            info.get("network", "-"),
            info.get("rpc", "-"),
            info.get("explorer", "-"),
        ]))
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evm-token-check",
        description=(
            "Read-only CLI that lists factual fields about an EVM token or "
            "contract from a JSON-RPC endpoint you supply."
        ),
    )
    parser.add_argument(
        "address", nargs="?", default=None,
        help="Contract address (0x-prefixed, 20 bytes)",
    )
    parser.add_argument(
        "--list-chains",
        action="store_true",
        help="print the --chain presets (chain id, network, no-key RPC host, explorer) and exit",
    )
    parser.add_argument(
        "--rpc-url",
        metavar="URL",
        default=None,
        help="JSON-RPC endpoint (default: env %s). Only its host is printed in reports."
        % ENV_RPC_URL,
    )
    parser.add_argument(
        "--chain",
        metavar="NAME_OR_ID",
        type=parse_chain,
        default=None,
        help=(
            "Expected chain preset: "
            + ", ".join("%s (%s)" % item for item in CHAIN_PRESETS.items())
            + ", or a numeric chain id. "
            "When set, eth_chainId is compared and a mismatch is warned. "
            "Omit to accept any EVM chain."
        ),
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help="per-request timeout in seconds (default: %(default)s)",
    )
    parser.add_argument("--out", metavar="FILE", help="write the report to FILE instead of stdout")
    parser.add_argument(
        "--log-window",
        type=int,
        default=DEFAULT_LOG_WINDOW,
        metavar="BLOCKS",
        help=(
            "Bounded Transfer-log window in blocks ending at the latest block "
            "(default: %%(default)s, max %s)." % MAX_LOG_WINDOW
        ),
    )
    parser.add_argument("--version", action="version", version="evm-token-check " + __version__)
    return parser


def _resolve_rpc_url(args, environ):
    url = args.rpc_url or environ.get(ENV_RPC_URL)
    if not url or not str(url).strip():
        raise ValueError(
            "an RPC URL is required: pass --rpc-url or set %s" % ENV_RPC_URL
        )
    return validate_rpc_url(str(url).strip())


def main(argv=None, rpc=None, stdout=None, stderr=None, environ=None):
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    environ = environ if environ is not None else os.environ
    parser = build_parser()
    # argparse writes usage and --version to sys.stdout / sys.stderr.
    old_out, old_err = sys.stdout, sys.stderr
    try:
        sys.stdout, sys.stderr = stdout, stderr
        try:
            args = parser.parse_args(argv)
        except SystemExit as exc:
            return int(exc.code) if exc.code is not None else 0
    finally:
        sys.stdout, sys.stderr = old_out, old_err

    if args.list_chains:
        stdout.write(render_chain_list())
        return 0
    if args.address is None:
        print("error: a contract address is required (or use --list-chains)", file=stderr)
        return 2

    try:
        address = normalize_address(args.address)
    except ValueError as exc:
        print("error: %s" % exc, file=stderr)
        return 2

    if args.timeout <= 0:
        print("error: --timeout must be greater than 0", file=stderr)
        return 2
    if args.log_window < 1 or args.log_window > MAX_LOG_WINDOW:
        print(
            "error: --log-window must be between 1 and %s" % MAX_LOG_WINDOW,
            file=stderr,
        )
        return 2

    try:
        url = _resolve_rpc_url(args, environ)
    except ValueError as exc:
        print("error: %s" % exc, file=stderr)
        return 2

    if rpc is None:
        rpc = Rpc(url, timeout=args.timeout)
    elif getattr(rpc, "url", None) in (None, ""):
        rpc.url = url

    preset = None
    expected = None
    if args.chain is not None:
        preset, expected = args.chain

    try:
        report = inspect(
            rpc,
            address,
            chain_preset=preset,
            expected_chain_id=expected,
            log_window=args.log_window,
        )
    except RpcError as exc:
        print("error: %s" % exc, file=stderr)
        return 2
    except ValueError as exc:
        print("error: %s" % exc, file=stderr)
        return 2

    for warning in report.get("warnings") or []:
        print("warning: %s" % warning, file=stderr)

    text = render_json(report) if args.json else render_markdown(report)
    if args.out:
        try:
            with open(args.out, "w", encoding="utf-8") as handle:
                handle.write(text)
        except OSError as exc:
            print("error: could not write %s (%s)" % (args.out, exc), file=stderr)
            return 2
    else:
        stdout.write(text)
        if not text.endswith("\n"):
            stdout.write("\n")
    return 0
