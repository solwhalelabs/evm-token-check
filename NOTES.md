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
