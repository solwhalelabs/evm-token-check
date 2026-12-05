# evm-token-check report

- Address: `0x0bd7d308f8e1639fab988df18a8011f41eacad73`
- Chain: robinhood, id 4663
- RPC host: `https://rpc.mainnet.chain.robinhood.com`
- Generated at: 2026-12-05T21:13:48Z

> Selector present in bytecode, not proof the function is callable today.
> Sample of Transfer logs in a bounded block window. Not a complete holder set.

## Bytecode

- Present: yes
- Size: 2202 bytes

## ERC-20 fields

- name: WETH
- symbol: WETH
- decimals: 18
- totalSupply (raw integer): 35238894543288511597574

## Owner

- owner() did not answer. See Not checked.

## EIP-1967 proxy slots

- implementation: `0xc6b81b429797e0f555440b70cd99e032d7ae947e`
- admin: `0xa3acd31afb851b4eb9dad00f5204c01d924267df`

## Function selectors

| Group | Signature | Selector | In bytecode | Found in |
|---|---|---|---|---|
| mint | `mint(address,uint256)` | `0x40c10f19` | no | — |
| mint | `mint(uint256)` | `0xa0712d68` | no | — |
| mint | `mintTo(address,uint256)` | `0x449a52f8` | no | — |
| pause | `pause()` | `0x8456cb59` | no | — |
| pause | `unpause()` | `0x3f4ba83a` | no | — |
| pause | `paused()` | `0x5c975abb` | no | — |
| blacklist | `blacklist(address)` | `0xf9f92be4` | no | — |
| blacklist | `unBlacklist(address)` | `0x1a895266` | no | — |
| blacklist | `isBlacklisted(address)` | `0xfe575a87` | no | — |
| blacklist | `addBlackList(address)` | `0x0ecb93c0` | no | — |
| blacklist | `removeBlackList(address)` | `0xe4997dc5` | no | — |
| blacklist | `getBlackListStatus(address)` | `0x59bf1abe` | no | — |
| blacklist | `addToBlacklist(address)` | `0x44337ea1` | no | — |
| blacklist | `removeFromBlacklist(address)` | `0x537df3b6` | no | — |
| blacklist | `blacklisted(address)` | `0xdbac26e9` | no | — |

Selector present in bytecode, not proof the function is callable today.

## Transfer log sample

The Transfer log sample was not fetched. See Not checked.

## Not checked

- **owner**: owner() could not be read (execution reverted)
- **transfer_log_sample**: eth_getLogs for Transfer in blocks 130953318–130953318 could not be read (block range extends beyond current head block)

---

Not financial advice. This tool reports facts read from on-chain data at one moment in time. It does not rate a contract or issue a verdict. It is not a professional review.
