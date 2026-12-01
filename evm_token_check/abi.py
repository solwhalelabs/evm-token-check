"""Small ABI helpers for the M1 eth_call return types (stdlib only)."""

from __future__ import annotations


def strip_0x(value: str) -> str:
    if value.startswith(("0x", "0X")):
        return value[2:]
    return value


def hex_to_bytes(value: str) -> bytes:
    text = strip_0x(value or "")
    if len(text) % 2:
        text = "0" + text
    try:
        return bytes.fromhex(text)
    except ValueError as exc:
        raise ValueError("invalid hex data") from exc


def bytes_to_hex(data: bytes, padded: int | None = None) -> str:
    if padded is not None and len(data) < padded:
        data = (b"\x00" * (padded - len(data))) + data
    return "0x" + data.hex()


def parse_int(value) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if text.startswith(("0x", "0X")):
            return int(text, 16)
        return int(text, 10)
    raise ValueError("expected an integer or hex string")


def to_quantity(value: int) -> str:
    if value < 0:
        raise ValueError("quantity must be non-negative")
    return hex(value)


def normalize_address(value: str) -> str:
    text = (value or "").strip()
    raw = strip_0x(text)
    if len(raw) != 40:
        raise ValueError("address must be 20 bytes (0x plus 40 hex characters)")
    try:
        bytes.fromhex(raw)
    except ValueError as exc:
        raise ValueError("address contains non-hex characters") from exc
    return "0x" + raw.lower()


def address_from_word(data: bytes) -> str:
    """Take the last 20 bytes of a 32-byte ABI word (or a shorter padded word)."""
    if len(data) < 20:
        data = data.rjust(32, b"\x00")
    if len(data) > 32:
        data = data[:32]
    if len(data) < 32:
        data = data.rjust(32, b"\x00")
    return "0x" + data[12:32].hex()


def is_zero_address(address: str) -> bool:
    try:
        return normalize_address(address) == "0x" + ("00" * 20)
    except ValueError:
        return False


def decode_uint(data: bytes) -> int:
    if not data:
        raise ValueError("empty uint")
    if len(data) < 32:
        data = data.rjust(32, b"\x00")
    return int.from_bytes(data[:32], "big")


def decode_address(data: bytes) -> str:
    if not data:
        raise ValueError("empty address")
    if len(data) < 32:
        data = data.rjust(32, b"\x00")
    return address_from_word(data[:32])


def decode_string_or_bytes32(data: bytes) -> str:
    """Decode a dynamic ABI string, or a bytes32 name/symbol used by older tokens."""
    if not data:
        raise ValueError("empty string")
    if len(data) < 32:
        raise ValueError("string return is too short")
    if len(data) == 32:
        return _bytes32_to_text(data)
    offset = int.from_bytes(data[0:32], "big")
    if offset == 0 or offset + 32 > len(data):
        return _bytes32_to_text(data[:32])
    length = int.from_bytes(data[offset:offset + 32], "big")
    start = offset + 32
    end = start + length
    if end > len(data):
        raise ValueError("truncated ABI string")
    return data[start:end].decode("utf-8", errors="replace")


def _bytes32_to_text(word: bytes) -> str:
    return word.rstrip(b"\x00").decode("utf-8", errors="replace")
