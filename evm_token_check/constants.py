"""Well-known selectors, EIP-1967 slots, and chain presets.

Selector values are the first four bytes of keccak256(signature), hardcoded
so this package stays on the Python standard library.
"""

ZERO_ADDRESS = "0x" + ("00" * 20)

# eth_call selectors (no arguments).
SELECTOR_NAME = "0x06fdde03"          # name()
SELECTOR_SYMBOL = "0x95d89b41"        # symbol()
SELECTOR_DECIMALS = "0x313ce567"      # decimals()
SELECTOR_TOTAL_SUPPLY = "0x18160ddd"  # totalSupply()
SELECTOR_OWNER = "0x8da5cb5b"         # owner()

# Transfer(address,address,uint256) topic0.
TRANSFER_TOPIC = (
    "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
)

# EIP-1967 storage slots (bytes32(uint256(keccak256(slot name)) - 1)).
EIP1967_IMPLEMENTATION_SLOT = (
    "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
)
EIP1967_ADMIN_SLOT = (
    "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
)

# Well-known mint / pause / blacklist signatures looked up in bytecode.
# Presence in bytecode is not proof the function is callable today.
SELECTOR_GROUPS = (
    (
        "mint",
        (
            ("mint(address,uint256)", "0x40c10f19"),
            ("mint(uint256)", "0xa0712d68"),
            ("mintTo(address,uint256)", "0x449a52f8"),
        ),
    ),
    (
        "pause",
        (
            ("pause()", "0x8456cb59"),
            ("unpause()", "0x3f4ba83a"),
            ("paused()", "0x5c975abb"),
        ),
    ),
    (
        "blacklist",
        (
            ("blacklist(address)", "0xf9f92be4"),
            ("unBlacklist(address)", "0x1a895266"),
            ("isBlacklisted(address)", "0xfe575a87"),
            ("addBlackList(address)", "0x0ecb93c0"),
            ("removeBlackList(address)", "0xe4997dc5"),
            ("getBlackListStatus(address)", "0x59bf1abe"),
            ("addToBlacklist(address)", "0x44337ea1"),
            ("removeFromBlacklist(address)", "0x537df3b6"),
            ("blacklisted(address)", "0xdbac26e9"),
        ),
    ),
)

SELECTOR_PRESENT_NOTE = (
    "Selector present in bytecode, not proof the function is callable today."
)

TRANSFER_SAMPLE_LABEL = (
    "Sample of Transfer logs in a bounded block window. "
    "Not a complete holder set."
)

# --chain presets. A numeric chain id is also accepted at the CLI.
CHAIN_PRESETS = {
    "ethereum": 1,
    "bsc": 56,
    "flow": 747,
    "flow-testnet": 545,
    "avalanche": 43114,
    "avalanche-fuji": 43113,
    "taiko": 167000,
    "sonic": 146,
}

ENV_RPC_URL = "EVM_TOKEN_CHECK_RPC_URL"

# JSON-RPC methods this tool may issue. All are reads.
READ_METHODS = frozenset({
    "eth_chainId",
    "eth_getCode",
    "eth_call",
    "eth_getStorageAt",
    "eth_blockNumber",
    "eth_getLogs",
})

DEFAULT_LOG_WINDOW = 2000
MAX_LOG_WINDOW = 100_000
DEFAULT_TIMEOUT = 20

SCHEMA_ID = "evm-token-check/1"

DISCLAIMER = (
    "Not financial advice. This tool reports facts read from on-chain data "
    "at one moment in time. It does not rate a contract or issue a verdict. "
    "It is not a professional review."
)
