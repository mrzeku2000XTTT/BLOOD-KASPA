# Blood wallet: mature UTXO iterator and four-source input intake

This is an offline wallet planning component, not a live wallet. It adds the pinned SDK iterator as independently testable Blood code and plugs it into the existing watch-only `archive-plan` command. Existing watch lists, CLI arguments, on-disk formats, unsigned transaction bytes and permission boundaries remain unchanged.

## Implementation

* `iterator/iterator.blood` snapshots the supplied mature roster when created, without sorting or consulting a mutable context on each pull. A new intake first polls its FIFO stash, then the current stage, explicit priority queue, and finally the original source. Appending to a partially consumed stash preserves the pending tail. Replacing a stage leaves the other lanes untouched.
* A covenant-tagged record is skipped **on all four lanes**. The original priority roster always filters its matching source outpoints, even after its queue was drained or an entry skipped. Equality uses the full transaction ID and output index, not amount, address, script or object identity. Like the Rust method, this is not general deduplication. The watch planner separately refuses duplicate caller priority outpoints.
* `activate.py` checks the exact frozen watch-planner source and package checksums, adds this package to the staged workspace, and replaces the eager merged list with bounded polling. It preserves the planner's existing ordering (ascending with outpoint tie break or explicit descending), eligibility checks, root binding, input/output economics, and maximum-input check. The planner resolves priorities from eligible rows only; the caller cannot inject stash items, stage items, scripts, amounts, or spend authority. Single-transaction plans do not fabricate compound transaction stages.
* The observable exhaustion result is `None` for repeated ordinary iterator polls. The Blood cursor saturates at the snapshot end; it does not copy Rust's private increment beyond the last position. A later stash append or stage installation can still wake an exhausted **intake**, exactly where expected. Synthetic input rows are test-only. The public wallet path checks real archive row eligibility; it does not receive synthetic rows.

## Reproduce without network

Checkout objects must already exist locally. Set `BLOOD` to the absolute Blood 0.0.22 binary (with its matching runtime, compiler/linker and standard library available), and `NODE_CHECKOUT` / `RUST_CHECKOUT` to local git checkouts containing the pinned commits below. Python 3, bash, tar and git are required. Scripts use new private temporary workspaces and compiler databases, and never modify either checkout. No wallet files, signing keys, public RPC connections, or real funds are used.

    python3 check-reference.py "$NODE_CHECKOUT" "$RUST_CHECKOUT"
    ./verify-iterator.sh
    ./integrated-test.sh

The first script checks the reference input hashes, not just the branch names. The isolated Blood build regenerates and checks all per-poll test cases and compares all results in VM and native release. The integration run uses the frozen native planner's tests, CLI and canonical unsigned archived transactions, not a new facsimile of the planner. The release smoke script provisions only temporary archived fixtures, verifies that all read-only files stay byte-identical and exercises current-unsynced refusal.

## Evidence and limitations

See `verification.json` for executed checks and `trace-reference.json` for all inputs, operations and expected results. The deterministic trace oracle is an independent Python queue model derived from the original source; it is **not** represented as a full Rust SDK run. Canonical archive planning is compared with the original pinned watch-only manifest. This does not implement dynamic wallet-account updates, compound transaction generation, payment control, PSKB signing, private-key handling, broadcast, live UTXO availability, or synchronization.

Blood-Kaspa baseline: `af165877c1a14147f301f0ef1d7136371c74806b`. Rusty Kaspa v2.3.0 source: `2607c4629fe3eddad4e957247c6955358fc96e04`. The relevant upstream behaviors are [UtxoIterator snapshot and next](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/utxo/iterator.rs#L13-L26), [SDK intake order, stash and covenant filtering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/tx/generator/generator.rs#L601-L655), and [outpoint identity and equality](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/client/src/utxo.rs#L204-L275).
