# Contributing to evm-token-check

Thanks for helping. This is a small, read-only tool. Changes are easiest to review when they are small and come with a test.

## Ground rules

- Read-only. The client may only issue the methods in `READ_METHODS` in `evm_token_check/constants.py`. The tool never accepts a key, never signs and never sends a transaction. A change that needs a write method will not be merged.
- Facts only. The report lists what was read from the endpoint. It does not rate a contract and does not give a verdict. There is no rating or verdict field in the JSON.
- Standard library only. No third-party runtime dependencies. Selector values are written out as constants, so the package does not need a hashing library.
- Anything the tool could not read goes under **Not checked** with the reason. Do not drop it silently and do not guess.
- If you add a check, add its limits to the README sections **Limits** and **Not checked** in the same pull request.

## Set up

Needs Python 3.11 or newer. There is nothing to install:

```bash
git clone https://github.com/solwhalelabs/evm-token-check.git
cd evm-token-check
python3 -m evm_token_check --version
```

To try the tool you need a JSON-RPC endpoint. Copy `.env.example` or pass `--rpc-url`. Do not commit an endpoint URL that contains an API key.

## Run the tests

The tests replay recorded or scripted JSON-RPC responses and do not use the network.

```bash
python3 -m unittest discover -s tests -t .
```

Tests live in `tests/`: `test_abi.py` (encoding and decoding), `test_checks.py` (the checks and chain presets), `test_cli_report.py` (options, exit codes, Markdown and JSON output) and `test_rpc.py` (the client). Recorded responses are in `tests/fixtures/`.

## Adding a chain preset

1. Add the name and chain id to `CHAIN_PRESETS` in `evm_token_check/constants.py`.
2. Add the name to the help text and the error message in `evm_token_check/cli.py`.
3. Add a test next to `test_avalanche_preset_matches` in `tests/test_checks.py`.
4. Add the chain id, the endpoint host and a link to where you found them to the README. Note that the chain is not affiliated with this project.

## Pull request checklist

- [ ] The change is small and does one thing.
- [ ] `python3 -m unittest discover -s tests -t .` passes.
- [ ] New behaviour has a test. Bug fixes have a test that failed before the fix.
- [ ] No new dependencies, no write methods, no keys or API keys in the code, tests or fixtures.
- [ ] Output stays factual: no rating, no verdict, and unreadable items are listed under Not checked.
- [ ] README is updated if an option, a check or the output changed.

## Reporting a problem

Open an issue with the command you ran, the contract address, the chain and the output. Remove any RPC URL that contains an API key. For a security concern, email hello@solwhalelabs.com instead of opening an issue.

Good first issues are labelled `good first issue`.
