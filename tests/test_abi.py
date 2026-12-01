from evm_token_check.abi import (
    decode_address,
    decode_string_or_bytes32,
    decode_uint,
    hex_to_bytes,
    is_zero_address,
    normalize_address,
    parse_int,
    to_quantity,
)
from evm_token_check.constants import ZERO_ADDRESS

from .base import NoNetworkTestCase, encode_address, encode_bytes32, encode_string, encode_uint


class AbiTests(NoNetworkTestCase):
    def test_normalize_address_lowercases(self):
        self.assertEqual(
            normalize_address("0xAABBCCDDEEFF00112233445566778899AABBCCDD"),
            "0xaabbccddeeff00112233445566778899aabbccdd",
        )

    def test_normalize_address_rejects_bad_length(self):
        with self.assertRaises(ValueError):
            normalize_address("0x1234")
        with self.assertRaises(ValueError):
            normalize_address("0x" + ("11" * 21))

    def test_normalize_address_rejects_non_hex(self):
        with self.assertRaises(ValueError):
            normalize_address("0x" + ("zz" * 20))

    def test_decode_uint(self):
        self.assertEqual(decode_uint(hex_to_bytes(encode_uint(6))), 6)
        self.assertEqual(decode_uint(hex_to_bytes(encode_uint(0))), 0)

    def test_decode_address(self):
        addr = "0x1111111111111111111111111111111111111111"
        self.assertEqual(decode_address(hex_to_bytes(encode_address(addr))), addr)

    def test_decode_abi_string(self):
        data = hex_to_bytes(encode_string("USD Coin"))
        self.assertEqual(decode_string_or_bytes32(data), "USD Coin")

    def test_decode_bytes32_name(self):
        data = hex_to_bytes(encode_bytes32("MKR"))
        self.assertEqual(decode_string_or_bytes32(data), "MKR")

    def test_decode_string_rejects_empty(self):
        with self.assertRaises(ValueError):
            decode_string_or_bytes32(b"")

    def test_decode_string_truncated(self):
        # offset 32, length 8, but no payload bytes
        blob = (32).to_bytes(32, "big") + (8).to_bytes(32, "big")
        with self.assertRaises(ValueError):
            decode_string_or_bytes32(blob)

    def test_is_zero_address(self):
        self.assertTrue(is_zero_address(ZERO_ADDRESS))
        self.assertTrue(is_zero_address("0x" + ("00" * 20)))
        self.assertFalse(is_zero_address("0x1111111111111111111111111111111111111111"))

    def test_parse_int_and_quantity(self):
        self.assertEqual(parse_int("0x38"), 56)
        self.assertEqual(parse_int("56"), 56)
        self.assertEqual(parse_int(1), 1)
        self.assertEqual(to_quantity(0), "0x0")
        self.assertEqual(to_quantity(56), "0x38")
        with self.assertRaises(ValueError):
            to_quantity(-1)
