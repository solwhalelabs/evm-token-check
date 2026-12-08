# evm-token-check

A read-only command-line tool that lists factual fields about an EVM token or contract. It reads from a JSON-RPC endpoint you supply. It does not rate the contract or issue a verdict.

- Python 3.11+, [standard library](https://docs.python.org/3/library/) only. No third-party package dependencies.
- The tool only issues read JSON-RPC methods. It does not accept keys, does not sign, and does not send transactions.
- Markdown output by default; JSON with `--json`.
- MIT licensed. Author: [SolWhale Labs](https://github.com/solwhalelabs).

This project is not affiliated with Golem, BNB Chain, Flow, Avalanche, Taiko, Sonic, Base, Coinbase, Arbitrum, Optimism, Robinhood, Cronos, or Crypto.com.

## What's new (6 Dec 2026)

- **Cronos presets.** `--chain cronos` and `cronos-testnet`. Both listed RPC hosts answered `eth_chainId` with the expected id on 6 Dec 2026 ([NOTES.md](NOTES.md)). Each preset has a recorded offline fixture.

## What's new (5 Dec 2026)

Built during the Base Stocks Maxxing Season quest window (5 Nov to 12 Dec 2026). Each item below is its own dated commit on 5 Dec 2026.

- **Base, Arbitrum, Optimism and Robinhood Chain presets.** `--chain base`, `base-sepolia`, `arbitrum`, `arbitrum-sepolia`, `optimism`, `optimism-sepolia`, `robinhood` and `robinhood-testnet`, plus `--list-chains`. Every listed RPC host answered `eth_chainId` with the expected id on 5 Dec 2026 ([NOTES.md](NOTES.md)). Each preset has a recorded offline fixture.
- **Stock-token report for tokenized stocks on Base.** `evm-token-check stock-report` reads the Base Tokenized Stocks API and, optionally, the token contracts on Base, and lists multiplier, paused features, NAV age and supply side by side. See [Stock-token report (Base)](#stock-token-report-base).
- **Live runs saved** in [`docs/evidence/`](docs/evidence/) (5 Dec 2026, 23:13 EET).

## Install and quick start

Install straight from GitHub (the package is not on PyPI). Needs Python 3.11 or newer and nothing else:

```bash
python3 -m pip install git+https://github.com/solwhalelabs/evm-token-check.git
evm-token-check 0xdAC17F958D2ee523a2206206994597C13D831ec7 --chain ethereum --rpc-url https://rpc.mevblocker.io --log-window 50
```

The second line reads Tether USD (USDT) on Ethereum through an RPC endpoint that needs no key, and prints a Markdown report. Add `--json` for JSON. Use your own endpoint for regular use: many shared nodes limit `eth_getLogs`, which is why the example uses a small `--log-window`.

![Terminal output of evm-token-check for USDT on Ethereum: bytecode size, ERC-20 fields, owner, selector table and a Transfer log sample](docs/quickstart.png)

The screenshot is the real output of that command. Contributing: see [CONTRIBUTING.md](CONTRIBUTING.md).

## What it checks

Given a contract address and a JSON-RPC endpoint, the default path reports:

| Field | How it is read | Notes |
|---|---|---|
| Bytecode present, and its size | `eth_getCode` | An empty result is reported as no bytecode at the address. |
| ERC-20 `name`, `symbol`, `decimals`, `totalSupply` | `eth_call` | Included where the call succeeds. `totalSupply` is the raw integer. Older tokens that return `bytes32` for name or symbol are decoded as well. |
| `owner()` | `eth_call` | Included if the contract answers. The report also states whether that address is the zero address. |
| EIP-1967 proxy slots | `eth_getStorageAt` | Implementation and admin slots. A zero value is reported as not set. |
| Well-known `mint`, `pause`, and `blacklist` function selectors | Bytecode search | Described as: selector present in bytecode, not proof the function is callable today. If the EIP-1967 implementation slot is set, that contract's bytecode is searched too. |
| A bounded `Transfer` log window | `eth_blockNumber` and `eth_getLogs` | Labelled as a sample, not a complete holder set. The window size is set with `--log-window` (default 2000 blocks ending at the latest block). |

Unreadable items go under **Not checked** in the report, with the reason.

`--chain ethereum` expects chain id 1. `--chain bsc` expects chain id 56. `--chain flow` expects chain id 747. `--chain flow-testnet` expects chain id 545. `--chain avalanche` expects chain id 43114. `--chain avalanche-fuji` expects chain id 43113. `--chain taiko` expects chain id 167000. `--chain sonic` expects chain id 146. The Base, Arbitrum, Optimism and Robinhood Chain presets are listed in the table under [Base, Arbitrum, Optimism and Robinhood Chain](#base-arbitrum-optimism-and-robinhood-chain). The Cronos presets are listed under [Cronos EVM](#cronos-evm). `--list-chains` prints every preset. A numeric chain id is also accepted, so the tool can be pointed at any EVM chain. When `--chain` is set, `eth_chainId` is compared with that preset and a mismatch is warned (the report is still written). When `--chain` is omitted, the reported chain id is recorded and any EVM chain is accepted.

## Limits

- The report reflects only what the supplied endpoint returns at one moment in time.
- A function selector in bytecode is not proof that the function is callable today. False matches are possible because the search looks for the four-byte sequence in the bytecode.
- When the address is a proxy, selectors found only in the proxy bytecode may not describe the implementation, and the other way around. The report says where each selector was found (`address`, `implementation`, or both).
- Only EIP-1967 implementation and admin slots are read. Other proxy patterns, including EIP-1167 minimal proxies, are not decoded.
- The Transfer log window is a sample for that block range, not a complete holder set. Unique `from` / `to` counts in the sample are not holdings.
- `name` / `symbol` handle the standard ABI string and the older `bytes32` return shape. Other non-standard returns are listed under Not checked.
- The tool does not follow on-chain metadata URIs or identify who an owner is.

## Not checked

These are out of scope and are not attempted:

- Honeypot or sell behaviour
- Liquidity-lock claims
- Who an owner is (names, labels, exchange or fund attribution)
- Whether a listed selector is callable today
- A complete holder set
- Proxy patterns other than the EIP-1967 slots above
- Write paths, keys, or signing

A live report also has a **Not checked** section for items that could not be read on that run (revert, empty result, or endpoint error).

If the Transfer-log request fails, the report preserves the RPC error and suggests trying a smaller `--log-window`. A block or result limit is one possible cause, not a diagnosis.

## Install

Requires Python 3.11+.

From a clone of this repository you can run the module without installing it:

```bash
python3 -m evm_token_check --version
```

Or install the package (this also provides the `evm-token-check` command, which is equivalent to `python3 -m evm_token_check`):

```bash
python3 -m pip install .
evm-token-check --version
```

## Usage

Set a JSON-RPC endpoint with `--rpc-url` or the `EVM_TOKEN_CHECK_RPC_URL` environment variable. There is no built-in default endpoint. A placeholder is in [`.env.example`](.env.example). Only the scheme and host of the URL are printed in reports, never the full URL, because endpoints often carry API keys in the path or query.

### Ethereum (chain id 1)

USD Coin (USDC) is shown as a well-known ERC-20 on Ethereum.

```bash
# Markdown report (default)
python3 -m evm_token_check 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 \
  --chain ethereum --rpc-url "$EVM_TOKEN_CHECK_RPC_URL"

# JSON
python3 -m evm_token_check 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 \
  --chain ethereum --rpc-url "$EVM_TOKEN_CHECK_RPC_URL" --json
```

### BNB Smart Chain (chain id 56)

Tether USD (USDT) on BNB Smart Chain is shown as a well-known ERC-20.

```bash
python3 -m evm_token_check 0x55d398326f99059fF775485246999027B3197955 \
  --chain bsc --rpc-url "$EVM_TOKEN_CHECK_RPC_URL"
```

### Flow EVM mainnet (chain id 747)

Wrapped FLOW (WFLOW) is shown as a well-known ERC-20 on Flow EVM. The chain id and RPC host below come from Flow's [network information](https://developers.flow.com/build/evm/networks) page. The contract address comes from Flow's [DeFi contracts on mainnet](https://developers.flow.com/defi/defi-contracts-mainnet) page. There is still no built-in default endpoint; pass the host with `--rpc-url` or `EVM_TOKEN_CHECK_RPC_URL`.

```bash
python3 -m evm_token_check 0xd3bF53DAC106A0290B0483EcBC89d40FcC961f3e \
  --chain flow --rpc-url https://mainnet.evm.nodes.onflow.org
```

### Flow EVM testnet (chain id 545)

The chain id and RPC host below also come from Flow's [network information](https://developers.flow.com/build/evm/networks) page.

```bash
python3 -m evm_token_check 0xYourContractAddress \
  --chain flow-testnet --rpc-url https://testnet.evm.nodes.onflow.org
```

### Avalanche C-Chain (chain id 43114)

Wrapped AVAX (WAVAX) is shown as a well-known ERC-20 on Avalanche C-Chain. The chain id and RPC host below come from Avalanche's [Primary Network](https://docs.avax.network/docs/primary-network) page (also at [build.avax.network](https://build.avax.network/docs/primary-network)). The contract address comes from Avalanche's [C-Chain explorer page for WAVAX](https://docs.avax.network/explorer/mainnet/c-chain/address/0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7) (the same contract is listed on the [AVAX token page](https://docs.avax.network/explorer/mainnet/token)). There is still no built-in default endpoint; pass the host with `--rpc-url` or `EVM_TOKEN_CHECK_RPC_URL`.

```bash
python3 -m evm_token_check 0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7 \
  --chain avalanche --rpc-url https://api.avax.network/ext/bc/C/rpc
```

### Avalanche Fuji testnet (chain id 43113)

The chain id and RPC host below also come from Avalanche's [Primary Network](https://docs.avax.network/docs/primary-network) page.

```bash
python3 -m evm_token_check 0xYourContractAddress \
  --chain avalanche-fuji --rpc-url https://api.avax-test.network/ext/bc/C/rpc
```

### Taiko Alethia mainnet (chain id 167000)

The chain id, RPC host, and explorer below come from Taiko's [Connect to Taiko](https://docs.taiko.xyz/quickstart/connect) page. Contracts can be looked up on [Taikoscan](https://taikoscan.io). There is still no built-in default endpoint; pass the host with `--rpc-url` or `EVM_TOKEN_CHECK_RPC_URL`.

```bash
python3 -m evm_token_check 0xYourContractAddress \
  --chain taiko --rpc-url https://rpc.mainnet.taiko.xyz
```

### Sonic mainnet (chain id 146)

The chain id, RPC host, and explorer below come from Sonic's [Getting Started](https://docs.soniclabs.com/sonic/build-on-sonic/getting-started) page. Contracts can be looked up on [SonicScan](https://sonicscan.org). There is still no built-in default endpoint; pass the host with `--rpc-url` or `EVM_TOKEN_CHECK_RPC_URL`.

```bash
python3 -m evm_token_check 0xYourContractAddress \
  --chain sonic --rpc-url https://rpc.soniclabs.com
```

### Base, Arbitrum, Optimism and Robinhood Chain

Chain ids, RPC hosts and explorers below come from each network's own docs (linked in the table). On 5 Dec 2026 every RPC host in the table answered a read-only `eth_chainId` call with the listed chain id (log in [NOTES.md](NOTES.md)). These hosts need no key but are rate-limited, so use your own endpoint for regular use. The tool never picks an endpoint for you: pass it with `--rpc-url` or `EVM_TOKEN_CHECK_RPC_URL`.

| `--chain` | Chain id | Network | RPC host (no key) | Explorer | Source |
|---|---|---|---|---|---|
| `base` | 8453 | Base mainnet | `https://mainnet.base.org` | [basescan.org](https://basescan.org) | [docs](https://docs.base.org/base-chain/quickstart/connecting-to-base) |
| `base-sepolia` | 84532 | Base Sepolia testnet | `https://sepolia.base.org` | [sepolia.basescan.org](https://sepolia.basescan.org) | [docs](https://docs.base.org/base-chain/quickstart/connecting-to-base) |
| `arbitrum` | 42161 | Arbitrum One | `https://arb1.arbitrum.io/rpc` | [arbiscan.io](https://arbiscan.io) | [docs](https://docs.arbitrum.io/build-decentralized-apps/reference/node-providers) |
| `arbitrum-sepolia` | 421614 | Arbitrum Sepolia testnet | `https://sepolia-rollup.arbitrum.io/rpc` | [sepolia.arbiscan.io](https://sepolia.arbiscan.io) | [docs](https://docs.arbitrum.io/build-decentralized-apps/reference/node-providers) |
| `optimism` | 10 | OP Mainnet | `https://mainnet.optimism.io` | [explorer.optimism.io](https://explorer.optimism.io) | [docs](https://docs.optimism.io/superchain/networks) |
| `optimism-sepolia` | 11155420 | OP Sepolia testnet | `https://sepolia.optimism.io` | [testnet-explorer.optimism.io](https://testnet-explorer.optimism.io) | [docs](https://docs.optimism.io/superchain/networks) |
| `robinhood` | 4663 | Robinhood Chain mainnet | `https://rpc.mainnet.chain.robinhood.com` | [robinhoodchain.blockscout.com](https://robinhoodchain.blockscout.com) | [docs](https://docs.robinhood.com/chain/connecting/) |
| `robinhood-testnet` | 46630 | Robinhood Chain testnet | `https://rpc.testnet.chain.robinhood.com` | [explorer.testnet.chain.robinhood.com](https://explorer.testnet.chain.robinhood.com) | [docs](https://docs.robinhood.com/chain/connecting/) |

#### Base mainnet (chain id 8453)

```bash
python3 -m evm_token_check 0x4200000000000000000000000000000000000006 \
  --chain base --rpc-url https://mainnet.base.org --log-window 1
```

Reads WETH. A recorded copy of this run is in `tests/fixtures/base_recorded.json`.

#### Base Sepolia testnet (chain id 84532)

```bash
python3 -m evm_token_check 0x4200000000000000000000000000000000000006 \
  --chain base-sepolia --rpc-url https://sepolia.base.org --log-window 1
```

Reads WETH. A recorded copy of this run is in `tests/fixtures/base_sepolia_recorded.json`.

#### Arbitrum One (chain id 42161)

```bash
python3 -m evm_token_check 0xaf88d065e77c8cC2239327C5EDb3A432268e5831 \
  --chain arbitrum --rpc-url https://arb1.arbitrum.io/rpc --log-window 1
```

Reads USDC. A recorded copy of this run is in `tests/fixtures/arbitrum_recorded.json`.

#### Arbitrum Sepolia testnet (chain id 421614)

```bash
python3 -m evm_token_check 0x75faf114eafb1BDbe2F0316DF893fd58CE46AA4d \
  --chain arbitrum-sepolia --rpc-url https://sepolia-rollup.arbitrum.io/rpc --log-window 1
```

Reads USDC. A recorded copy of this run is in `tests/fixtures/arbitrum_sepolia_recorded.json`.

#### OP Mainnet (chain id 10)

```bash
python3 -m evm_token_check 0x4200000000000000000000000000000000000006 \
  --chain optimism --rpc-url https://mainnet.optimism.io --log-window 1
```

Reads WETH. A recorded copy of this run is in `tests/fixtures/optimism_recorded.json`.

#### OP Sepolia testnet (chain id 11155420)

```bash
python3 -m evm_token_check 0x4200000000000000000000000000000000000006 \
  --chain optimism-sepolia --rpc-url https://sepolia.optimism.io --log-window 1
```

Reads WETH. A recorded copy of this run is in `tests/fixtures/optimism_sepolia_recorded.json`.

#### Robinhood Chain mainnet (chain id 4663)

```bash
python3 -m evm_token_check 0x0Bd7D308f8E1639FAb988df18A8011f41EAcAD73 \
  --chain robinhood --rpc-url https://rpc.mainnet.chain.robinhood.com --log-window 1
```

Reads WETH. A recorded copy of this run is in `tests/fixtures/robinhood_recorded.json`.

#### Robinhood Chain testnet (chain id 46630)

```bash
python3 -m evm_token_check 0x33e4191705c386532ba27cBF171Db86919200B94 \
  --chain robinhood-testnet --rpc-url https://rpc.testnet.chain.robinhood.com --log-window 1
```

Reads WETH. A recorded copy of this run is in `tests/fixtures/robinhood_testnet_recorded.json`.

### Cronos EVM

Chain ids, RPC hosts and explorers below come from Cronos's [Network Specifications](https://docs.cronos.com/introduction/introduction) page. On 6 Dec 2026 both RPC hosts in the table answered a read-only `eth_chainId` call with the listed chain id (log in [NOTES.md](NOTES.md)). These hosts need no key but are rate-limited, so use your own endpoint for regular use. The tool never picks an endpoint for you: pass it with `--rpc-url` or `EVM_TOKEN_CHECK_RPC_URL`. The native token symbol is CRO on mainnet and tCRO on testnet, per those docs.

| `--chain` | Chain id | Network | RPC host (no key) | Explorer | Source |
|---|---|---|---|---|---|
| `cronos` | 25 | Cronos EVM mainnet | `https://evm.cronos.com` | [explorer.cronos.com](https://explorer.cronos.com) | [docs](https://docs.cronos.com/introduction/introduction) |
| `cronos-testnet` | 338 | Cronos EVM testnet | `https://evm-t3.cronos.com` | [explorer.cronos.com/testnet](https://explorer.cronos.com/testnet) | [docs](https://docs.cronos.com/introduction/introduction) |

#### Cronos EVM mainnet (chain id 25)

```bash
python3 -m evm_token_check 0x5C7F8A570d578ED84E63fdFA7b1eE72dEae1AE23 \
  --chain cronos --rpc-url https://evm.cronos.com --log-window 1
```

Reads WCRO, listed on Cronos's [token contract addresses](https://docs.cronos.com/for-dapp-developers/chain-integration/token-contract-addresses) page. A recorded copy of this run is in `tests/fixtures/cronos_recorded.json`.

#### Cronos EVM testnet (chain id 338)

```bash
python3 -m evm_token_check 0x5C50653Ada833D649a718ba4D1Fb9e2EE49c202d \
  --chain cronos-testnet --rpc-url https://evm-t3.cronos.com --log-window 1
```

Reads WCRO, listed as a fee token on Cronos's [Chainlink oracles](https://docs.cronos.com/for-dapp-developers/dev-tools-and-integrations/oracles-chainlink) page. A recorded copy of this run is in `tests/fixtures/cronos_testnet_recorded.json`.

### Any EVM chain

```bash
# Omit --chain to accept whatever eth_chainId the endpoint reports
python3 -m evm_token_check 0xYourContractAddress --rpc-url "$EVM_TOKEN_CHECK_RPC_URL"

# Or pass a numeric chain id; a mismatch against eth_chainId is warned
python3 -m evm_token_check 0xYourContractAddress --chain 137 --rpc-url "$EVM_TOKEN_CHECK_RPC_URL"
```

| Option | Meaning |
|---|---|
| `address` | Contract address, 0x-prefixed, 20 bytes (required). |
| `--rpc-url URL` | JSON-RPC endpoint. If omitted, `EVM_TOKEN_CHECK_RPC_URL` is used. Required in one of those two forms. |
| `--chain NAME_OR_ID` | Expected chain preset: `ethereum` (1), `bsc` (56), `flow` (747), `flow-testnet` (545), `avalanche` (43114), `avalanche-fuji` (43113), or a numeric chain id. When set, `eth_chainId` is compared and a mismatch is warned. Omit to accept any EVM chain. |
| `--json` | Print JSON (`indent=2`) instead of Markdown. |
| `--log-window BLOCKS` | Bounded Transfer-log window, in blocks, ending at the latest block. Default 2000. Allowed range is 1–100000. |
| `--timeout SECONDS` | Per-request timeout. Default 20. |
| `--out FILE` | Write the report to `FILE` instead of stdout. |
| `--version` | Print `evm-token-check 0.2.0` and exit. |

Exit codes: `0` a report was written (a chain-id mismatch is a warning, not a failure), `2` an error (invalid address, missing or bad RPC URL, `--log-window` or `--timeout` out of range, or an RPC failure that stopped the run). Failures of individual reads are listed under `not_checked` and do not fail the process.

## Stock-token report (Base)

A read-only data and risk-check report for Coinbase-issued tokenized stocks on Base (Base's own wording in the [Tokenized Stocks API overview](https://docs.base.org/sdks/tokenized-stocks/overview)). It is market-infrastructure tooling: it shows reference data side by side so integrators can spot a stale NAV, an adjusted multiplier, a paused feature or a supply gap before they rely on a number. It does not connect a wallet, sign, send, place or route orders.

**Not investment advice.** The report does not suggest buying, selling or holding any token.

Base's docs say Coinbase tokenized stocks are available only to persons in eligible jurisdictions outside the United States. This tool only reads reference data. It offers no trading, and a token's presence in the report does not mean it is available to you.

```bash
# API values only
evm-token-check stock-report AAPLc SNDKc

# Also read the token contracts on Base and compare
evm-token-check stock-report AAPLc SNDKc PMc --rpc-url https://mainnet.base.org

# JSON, a different NAV age threshold, or a summary over every API record
evm-token-check stock-report AAPLc --json --nav-max-age-hours 72
evm-token-check stock-report --all
```

A token can be named by symbol (case does not matter) or by contract address. Exit code is 0 on success, 1 when no named token is in the API, 2 on usage or fetch errors.

**Data sources.** The [Tokenized Stocks API](https://docs.base.org/sdks/tokenized-stocks/overview) list endpoint `GET https://api.coinbase.com/v1/tokenized-stocks` ([reference](https://docs.base.org/sdks/tokenized-stocks/api-reference/list-tokenized-stocks)) needs no key. The tool follows `next_page_token` until it is omitted (`page_size=500`), and only issues GET to that one URL. On-chain reads use `eth_chainId` and `eth_call` only, and run only when the RPC reports chain id 8453. Function names come from the B20 interfaces in [base/base-std](https://github.com/base/base-std/tree/main/src/interfaces).

| Item | From the API (documented field) | From Base (with `--rpc-url`) | What the report shows |
|---|---|---|---|
| Multiplier | `multiplier` (already divided by 1e18) | `multiplier()` / 1e18 | Both values, whether they match, and a flag when it is not 1.0 (token units x multiplier = underlying shares, per the docs). |
| Paused features | `paused_features` (omitted when empty) | `pausedFeatures()` | Values named from the B20 `PausableFeature` enum: 0 TRANSFER, 1 MINT, 2 BURN, 3 SEIZE. A flag when any is paused or the two sources differ. |
| NAV/reference value | `nav_price`, `nav_price_updated_at` | not read | Value, timestamp (UTC), age in hours at report time, and status: within threshold, older than threshold, or no NAV data. Threshold: `--nav-max-age-hours`, default 24. The 24 h default is this tool's own choice, not a Base or Chainlink figure; Base's docs only say to apply staleness bounds before relying on `nav_price`. |
| Supply | `total_supply` (token units, omitted when zero) | `totalSupply()` / 10^`decimals()` | Both values, the difference, and the shares equivalent (API supply x multiplier). |
| Reference | `symbol`, `name`, `contract_address`, `decimals`, `isin`, `adgm_isin`, `first_mint_date` | `decimals()` | Listed as returned. A flag when on-chain decimals differ. |

The 0-3 names follow the B20 `PausableFeature` enum in base/base-std ([IB20.sol](https://github.com/base/base-std/blob/main/src/interfaces/IB20.sol), [roles and pause](https://github.com/base/base-std/blob/main/docs/b20/concepts/roles-and-pause.md)). On 5 Dec 2026 no listed token had a paused feature, so this mapping is tested on hand-written records only, not on a live paused token.

Notes from the API docs that the report follows: missing NAV data is not treated as a usable price; NAV is a Chainlink-based reference value, not a live bid/ask or execution price; feeds hold their last value outside market hours, so ages over weekends are often large; API numbers are JSON doubles, so supply and multiplier are compared with a small tolerance. `description` and `icon_url` are not used.

**Live runs (5 Dec 2026, 23:13 EET):** [stock-report-2026-12-05.md](docs/evidence/stock-report-2026-12-05.md) and [.json](docs/evidence/stock-report-2026-12-05.json) for AAPLc, SNDKc, PMc and NVDAc with on-chain reads (all supply, multiplier and paused values matched the API), and [stock-report-all-2026-12-05.md](docs/evidence/stock-report-all-2026-12-05.md) for the summary over all 478 records.

The JSON schema id is `evm-token-check/stock-report/1`. Top-level keys: `schema`, `generated_at`, `source`, `rpc`, `nav_max_age_hours`, `tokens`, `not_found`, `not_checked`, `note`, and `summary` with `--all`.

## JSON-RPC methods used

The client may issue only these methods, and all of them are reads:

`eth_chainId`, `eth_getCode`, `eth_call`, `eth_getStorageAt`, `eth_blockNumber`, `eth_getLogs`.

Any other method name, including ones that sign or send a transaction, is refused.

## Output format

**Markdown** is the default. It includes bytecode, ERC-20 fields, owner, EIP-1967 slots, the selector table, the Transfer log sample, any warnings, a Not checked list, and the disclaimer below.

**JSON** (`--json`) is a single object, schema id `evm-token-check/1`. Top-level keys:

`schema`, `tool`, `tool_version`, `generated_at`, `rpc_host`, `chain`, `address`, `bytecode`, `erc20`, `owner`, `eip1967`, `selectors`, `transfer_log_sample`, `warnings`, `not_checked`, `notes`.

There is no rating field and no verdict field. `total_supply` is a decimal string so uint256 values stay exact.

## Testing

The unit tests do not use the network (any socket connect fails the test). They replay recorded or scripted JSON-RPC responses, and a recorded Tokenized Stocks API page for the stock-token report:

```bash
python3 -m unittest discover -s tests -t .
```

## Disclaimer

Not financial advice. This tool reports facts read from on-chain data at one moment in time. It does not rate a contract or issue a verdict. It is not a professional review.

## Licence

[MIT](LICENSE) © 2026 SolWhale Labs
