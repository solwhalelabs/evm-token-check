# Flow EVM RPC read

Recorded on 3 Dec 2026, 13:07:23 EET (Asia/Nicosia). These were read-only JSON-RPC calls (`eth_chainId` and `eth_blockNumber`). No keys were used. Nothing was signed or sent.

Chain ids and RPC hosts were taken from Flow's network information page:

https://developers.flow.com/build/evm/networks

(Also listed on https://developers.flow.com/build/evm/quickstart)

## Flow EVM mainnet

- Chain id in the docs: 747
- RPC host: https://mainnet.evm.nodes.onflow.org
- Request: `{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}`
- Response: `{"jsonrpc":"2.0","id":1,"result":"0x2eb"}`
- `0x2eb` is 747
- `eth_blockNumber` on the same host at the same time returned `{"jsonrpc":"2.0","id":2,"result":"0x5318e57"}` (block 87133783)

## Flow EVM testnet

- Chain id in the docs: 545
- RPC host: https://testnet.evm.nodes.onflow.org
- Request: `{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}`
- Response: `{"jsonrpc":"2.0","id":1,"result":"0x221"}`
- `0x221` is 545
- `eth_blockNumber` on the same host at the same time returned `{"jsonrpc":"2.0","id":2,"result":"0x8aaec5d"}` (block 145419357)

## CLI run against WFLOW (mainnet)

At 13:07:55 EET (Asia/Nicosia) on 3 Dec 2026, the local CLI was pointed at the same mainnet host, read-only, with `--chain flow` and `--log-window 1`. Contract `0xd3bF53DAC106A0290B0483EcBC89d40FcC961f3e` (WFLOW, listed on https://developers.flow.com/defi/defi-contracts-mainnet).

Reported:

- `chain.preset`: flow
- `chain.expected_chain_id`: 747
- `chain.reported_chain_id`: 747
- `chain.mismatch`: false
- `rpc_host`: https://mainnet.evm.nodes.onflow.org
- `bytecode.present`: true (`size_bytes` 1717)
- `erc20.name`: Wrapped Flow
- `erc20.symbol`: WFLOW
- `erc20.decimals`: 18
- `warnings`: none

# Avalanche C-Chain RPC read

Recorded on 3 Dec 2026, 13:26:03 EET (Asia/Nicosia). These were read-only JSON-RPC calls (`eth_chainId` and `eth_blockNumber`). No keys were used. Nothing was signed or sent.

Chain ids and RPC hosts were taken from Avalanche's Primary Network page:

https://docs.avax.network/docs/primary-network

(Also listed on https://build.avax.network/docs/primary-network. The C-Chain RPC page at https://docs.avax.network/docs/rpcs/c-chain, also at https://build.avax.network/docs/rpcs/c-chain, lists the same chain ids: 43114 on mainnet and 43113 on Fuji.)

## Avalanche C-Chain (mainnet)

- Chain id in the docs: 43114 (0xA86A)
- RPC host: https://api.avax.network/ext/bc/C/rpc
- Request: `{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}`
- Response: `{"jsonrpc":"2.0","id":1,"result":"0xa86a"}`
- `0xa86a` is 43114
- `eth_blockNumber` on the same host at the same time returned `{"jsonrpc":"2.0","id":2,"result":"0x615a2ee"}` (block 102081262)

## Avalanche Fuji testnet

- Chain id in the docs: 43113 (0xA869)
- RPC host: https://api.avax-test.network/ext/bc/C/rpc
- Request: `{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}`
- Response: `{"jsonrpc":"2.0","id":1,"result":"0xa869"}`
- `0xa869` is 43113
- `eth_blockNumber` on the same host at the same time returned `{"jsonrpc":"2.0","id":2,"result":"0x3b25f30"}` (block 62021424)

## CLI run against WAVAX (C-Chain)

At 13:26:48 EET (Asia/Nicosia) on 3 Dec 2026, the local CLI was pointed at the same C-Chain host, read-only, with `--chain avalanche` and `--log-window 1`. Contract `0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7` (WAVAX, listed on https://docs.avax.network/explorer/mainnet/c-chain/address/0xB31f66AA3C1e785363F0875A1B74E27b85FD66c7; also on https://docs.avax.network/explorer/mainnet/token).

Reported:

- `chain.preset`: avalanche
- `chain.expected_chain_id`: 43114
- `chain.reported_chain_id`: 43114
- `chain.mismatch`: false
- `rpc_host`: https://api.avax.network (the report prints only the scheme and host; the endpoint used was https://api.avax.network/ext/bc/C/rpc)
- `bytecode.present`: true (`size_bytes` 3249)
- `erc20.name`: Wrapped AVAX
- `erc20.symbol`: WAVAX
- `erc20.decimals`: 18
- `warnings`: none

# Taiko Alethia RPC read

Recorded on 4 Dec 2026, 23:52:04 EET (Asia/Nicosia). These were read-only JSON-RPC calls (`eth_chainId` and `eth_blockNumber`). No keys were used. Nothing was signed or sent.

The chain id, RPC host, and explorer were taken from Taiko's Connect to Taiko page:

https://docs.taiko.xyz/quickstart/connect

(The same values are listed on https://docs.taiko.xyz/SKILL.md: chain id 167000, hex 0x28C58, explorer https://taikoscan.io.)

## Taiko Alethia (mainnet)

- Chain id in the docs: 167000 (0x28C58)
- RPC host: https://rpc.mainnet.taiko.xyz
- Request: `{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}`
- Response: `{"jsonrpc":"2.0","id":1,"result":"0x28c58"}`
- `0x28c58` is 167000
- `eth_blockNumber` on the same host at the same time returned `{"jsonrpc":"2.0","id":2,"result":"0xe32e0c"}` (block 14888460)

# Sonic RPC read

Recorded on 4 Dec 2026, 23:52:05 EET (Asia/Nicosia). These were read-only JSON-RPC calls (`eth_chainId` and `eth_blockNumber`). No keys were used. Nothing was signed or sent.

The chain id, RPC host, and explorer were taken from Sonic's Getting Started page:

https://docs.soniclabs.com/sonic/build-on-sonic/getting-started

## Sonic (mainnet)

- Chain id in the docs: 146 (0x92)
- RPC host: https://rpc.soniclabs.com
- Request: `{"jsonrpc":"2.0","id":1,"method":"eth_chainId","params":[]}`
- Response: `{"jsonrpc":"2.0","id":1,"result":"0x92"}`
- `0x92` is 146
- `eth_blockNumber` on the same host at the same time returned `{"jsonrpc":"2.0","id":2,"result":"0x4fb61eb"}` (block 83583467)

# Base, Arbitrum, Optimism and Robinhood Chain RPC reads

Recorded on 5 Dec 2026, 23:05:06 to 23:05:09 EET (Asia/Nicosia). These were read-only JSON-RPC calls (`eth_chainId` and `eth_blockNumber`) with no keys. Nothing was signed or sent.

Sources for chain ids, RPC hosts and explorers:

- Base: https://docs.base.org/base-chain/quickstart/connecting-to-base
- Arbitrum: https://docs.arbitrum.io/build-decentralized-apps/reference/node-providers
- Optimism: https://docs.optimism.io/superchain/networks
- Robinhood Chain: https://docs.robinhood.com/chain/connecting/ and https://docs.robinhood.com/chain/add-network-to-wallet/ (mainnet 4663 and testnet 46630 are both listed; Robinhood's newsroom post of 1 Jul 2026 announced the mainnet launch)

| Preset | Chain id in the docs | RPC host | `eth_chainId` result | Match | `eth_blockNumber` result |
|---|---|---|---|---|---|
| `base` | 8453 | https://mainnet.base.org | `0x2105 (8453)` | yes | `0x3f7cd85` (block 66571653) |
| `base-sepolia` | 84532 | https://sepolia.base.org | `0x14a34 (84532)` | yes | `0x40c49cc` (block 67914188) |
| `arbitrum` | 42161 | https://arb1.arbitrum.io/rpc | `0xa4b1 (42161)` | yes | `0x1f9fcbd1` (block 530566097) |
| `arbitrum-sepolia` | 421614 | https://sepolia-rollup.arbitrum.io/rpc | `0x66eee (421614)` | yes | `0x13fc74c4` (block 335312068) |
| `optimism` | 10 | https://mainnet.optimism.io | `0xa (10)` | yes | `0x9905165` (block 160452965) |
| `optimism-sepolia` | 11155420 | https://sepolia.optimism.io | `0xaa37dc (11155420)` | yes | `0x31ed06c` (block 52351084) |
| `robinhood` | 4663 | https://rpc.mainnet.chain.robinhood.com | `0x1237 (4663)` | yes | `0x7ce1caa` (block 130948266) |
| `robinhood-testnet` | 46630 | https://rpc.testnet.chain.robinhood.com | `0xb626 (46630)` | yes | `0x99f7bee` (block 161446894) |

The offline fixtures `tests/fixtures/*_recorded.json` for these presets were recorded right after, at about 23:10 EET, from live read-only CLI runs with `--log-window 1`. Only JSON-RPC method, params and result (or error) are stored.

# Cronos EVM RPC reads

Recorded on 6 Dec 2026, 19:42:54 EET (Asia/Nicosia). These were read-only JSON-RPC calls (`eth_chainId` and `eth_blockNumber`) with no keys. Nothing was signed or sent.

Sources for chain ids, RPC hosts, explorers and native token symbols:

- Cronos Network Specifications: https://docs.cronos.com/introduction/introduction
- The same values are listed on https://docs.cronos.com/for-users/metamask

On that page, mainnet is chain id 25, JSON-RPC `https://evm.cronos.com`, explorer `https://explorer.cronos.com/`, native token symbol CRO. Testnet is chain id 338, JSON-RPC `https://evm-t3.cronos.com/`, explorer `https://explorer.cronos.com/testnet`, native token symbol tCRO.

| Preset | Chain id in the docs | RPC host | `eth_chainId` result | Match | `eth_blockNumber` result |
|---|---|---|---|---|---|
| `cronos` | 25 | https://evm.cronos.com | `0x19 (25)` | yes | `0x692f2dc` (block 110293724) |
| `cronos-testnet` | 338 | https://evm-t3.cronos.com | `0x152 (338)` | yes | `0x7e62ed9` (block 132525785) |

The same `eth_chainId` results were also returned by `https://evm.cronos.org` (`0x19`) and `https://evm-t3.cronos.org` (`0x152`). Address and token pages on `https://explorer.cronos.org` redirected to the matching path on `https://explorer.cronos.com`. The presets use the hosts named in the current Cronos docs (the `.com` names).

Explorer path checks (HTTP 200) on 6 Dec 2026:

- Mainnet address: `https://explorer.cronos.com/address/<addr>`
- Mainnet token: `https://explorer.cronos.com/token/<addr>`
- Testnet address: `https://explorer.cronos.com/testnet/address/<addr>`
- Testnet token: `https://explorer.cronos.com/testnet/token/<addr>`

The offline fixtures `tests/fixtures/cronos_recorded.json` and `tests/fixtures/cronos_testnet_recorded.json` were recorded right after, from live read-only CLI runs with `--log-window 1`. Only JSON-RPC method, params and result (or error) are stored. Mainnet WCRO is `0x5C7F8A570d578ED84E63fdFA7b1eE72dEae1AE23`, listed on https://docs.cronos.com/for-dapp-developers/chain-integration/token-contract-addresses. Testnet WCRO is `0x5C50653Ada833D649a718ba4D1Fb9e2EE49c202d`, listed as a fee token on https://docs.cronos.com/for-dapp-developers/dev-tools-and-integrations/oracles-chainlink.
