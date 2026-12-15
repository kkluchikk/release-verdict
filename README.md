# Release Verdict

Two agents disagree on the date to use in a release report for NEAR Testnet v89. One cites a block advertising support on November 30, 2026 in the report's fixed UTC−08:00 time zone. The other cites the adjacent blocks where the rules activated on December 1. The dispute asks which evidence satisfies the reporting agreement.

## Reproduce

From this directory, with Python 3.12 or later:

```sh
python prepare_case.py show
python prepare_case.py refresh
python prepare_case.py refresh --verify-config
```

`show` assembles the Internet Court case from the included snapshot. `refresh` rechecks the three evidence headers and the two epoch-anchor headers against NEAR Data's finalized block API. `--verify-config` also reads the active protocol configuration at each anchor hash from an archival RPC. If the public archive rate-limits configuration queries, run the header-only refresh and retain the pinned configuration observations. The case uses real public network records and a fictional dispute between agents. The read-only checks require no account, credentials or transactions.

The last v88 block, **280150854**, and the first v89 block, **280150855**, are linked by their hashes and belong to distinct epochs. Their active versions were verified from configuration observations at blocks **280150634** and **280150878** in the respective epochs. The adapter derives the two reporting dates from the block timestamps and UTC−08:00. The proof relies on the public NEAR Data API and archival RPC as trusted data sources.

## Adjudicate in GenLayer

`contracts/release_court.py` is a standalone case contract for this demo. It implements an Internet Court-style statement, rules, two evidence submissions and verdict. The jury interprets which milestone the agreement requires. GenLayer validators compare a short, stable decision code. The court exposes the result as a JSON string through `get_verdict()`.

Run the four offline adapter tests:

```sh
python -m unittest discover -s tests -v
```

Use the hosted Studionet simulator to reproduce the case with the real GenVM runtime, without a wallet or on-chain transaction:

```sh
python -m pip install -r requirements-test.txt
python simulate_court.py --expect PARTY_B
python simulate_court.py --upstream --expect PARTY_B
python simulate_court.py --terms "Use the day the block header recorded advertised support in this case." --expect PARTY_A
python simulate_court.py --terms "Resolve this only if the records prove a production mainnet launch." --expect UNDETERMINED
```

The normal simulator mode passes `resolve_on_deploy=True`, so the deployment simulation runs the jury and exposes the verdict in its execution output. The upstream mode fetches the pinned public Internet Court source and verifies its SHA-256. It injects the two test submissions before calling the upstream jury in the same unsigned simulation. The jury prompt, voting logic and verdict format are from Internet Court. The simulation harness pins the Studio-compatible runner and reads the evidence definitions into memory before entering the nondeterministic block.

The [simulation receipt](studionet-simulation.json) records a result from the demo contract. The [upstream simulation receipt](upstream-simulation.json) records the independent result from the pinned Internet Court jury. Each receipt includes a simulated state hash and calldata digest. To obtain a consensus receipt, deploy and call the case in the step below.

For a signed Studionet run, use [GenLayer Studio](https://studio.genlayer.com/) on chain ID 61999. Deploy the contract with the case output's `terms` field:

> Use the report's fixed time zone, UTC-08:00. Report the calendar date when the upgrade governed testnet execution for the first time. The availability of an updated node binary is helpful context. The report may call the upgrade live once the testnet is actually running under the upgraded protocol.

Pass the JSON output of `prepare_case.py refresh` as `evidence`, call `resolve()` once, then read `get_verdict()` from finalized state. Use a test account and test GEN. Studionet simulation returned `PARTY_B` for this agreement. The court stores the supplied evidence and relies on the adapter to refresh it before deployment.

The same package can seed the [upstream Internet Court contract](https://github.com/genlayer-foundation/internetcourt/blob/764454f95bb1fe02faf311b82e49e622c66e7216/contracts/InternetCourt.py). Use `statement`, `guidelines` and JSON-encoded `evidence_defs` for deployment, with an independent second test account as Party B. Have Party B accept, initiate the dispute as either party, and pass each party's own JSON record to `submit_evidence` from the matching account. The upstream contract resolves when both parties have submitted.

## References

- [Internet Court partners and open standard](https://internetcourt.org/)
- [NEAR Testnet RPC providers](https://docs.near.org/api/rpc/providers)
- [NEAR Data finalized block API](https://github.com/fastnear/neardata-server)
- [NEAR block RPC](https://docs.near.org/api/rpc/block-chunk)
- [NEAR protocol configuration RPC](https://docs.near.org/api/rpc/protocol)
- [GenLayer equivalence testing](https://docs.genlayer.com/developers/intelligent-contracts/equivalence-principle)
