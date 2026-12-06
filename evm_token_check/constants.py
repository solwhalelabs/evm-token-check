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
    "base": 8453,
    "base-sepolia": 84532,
    "arbitrum": 42161,
    "arbitrum-sepolia": 421614,
    "optimism": 10,
    "optimism-sepolia": 11155420,
    "robinhood": 4663,
    "robinhood-testnet": 46630,
    "cronos": 25,
    "cronos-testnet": 338,
}

# Reference details for the newer presets: network name, an RPC host that
# needs no key, the block explorer, and the page the values were taken from.
# The RPC host is only a suggestion printed by --list-chains; the tool still
# uses the endpoint you pass with --rpc-url (or the environment variable).
CHAIN_INFO = {
    "base": {
        "network": "Base mainnet",
        "rpc": "https://mainnet.base.org",
        "explorer": "https://basescan.org",
        "source": "https://docs.base.org/base-chain/quickstart/connecting-to-base",
    },
    "base-sepolia": {
        "network": "Base Sepolia testnet",
        "rpc": "https://sepolia.base.org",
        "explorer": "https://sepolia.basescan.org",
        "source": "https://docs.base.org/base-chain/quickstart/connecting-to-base",
    },
    "arbitrum": {
        "network": "Arbitrum One",
        "rpc": "https://arb1.arbitrum.io/rpc",
        "explorer": "https://arbiscan.io",
        "source": "https://docs.arbitrum.io/build-decentralized-apps/reference/node-providers",
    },
    "arbitrum-sepolia": {
        "network": "Arbitrum Sepolia testnet",
        "rpc": "https://sepolia-rollup.arbitrum.io/rpc",
        "explorer": "https://sepolia.arbiscan.io",
        "source": "https://docs.arbitrum.io/build-decentralized-apps/reference/node-providers",
    },
    "optimism": {
        "network": "OP Mainnet",
        "rpc": "https://mainnet.optimism.io",
        "explorer": "https://explorer.optimism.io",
        "source": "https://docs.optimism.io/superchain/networks",
    },
    "optimism-sepolia": {
        "network": "OP Sepolia testnet",
        "rpc": "https://sepolia.optimism.io",
        "explorer": "https://testnet-explorer.optimism.io",
        "source": "https://docs.optimism.io/superchain/networks",
    },
    "robinhood": {
        "network": "Robinhood Chain mainnet",
        "rpc": "https://rpc.mainnet.chain.robinhood.com",
        "explorer": "https://robinhoodchain.blockscout.com",
        "source": "https://docs.robinhood.com/chain/connecting/",
    },
    "robinhood-testnet": {
        "network": "Robinhood Chain testnet",
        "rpc": "https://rpc.testnet.chain.robinhood.com",
        "explorer": "https://explorer.testnet.chain.robinhood.com",
        "source": "https://docs.robinhood.com/chain/connecting/",
    },
    "cronos": {
        "network": "Cronos EVM mainnet",
        "rpc": "https://evm.cronos.com",
        "explorer": "https://explorer.cronos.com",
        "source": "https://docs.cronos.com/introduction/introduction",
    },
    "cronos-testnet": {
        "network": "Cronos EVM testnet",
        "rpc": "https://evm-t3.cronos.com",
        "explorer": "https://explorer.cronos.com/testnet",
        "source": "https://docs.cronos.com/introduction/introduction",
    },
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
