# TN10 stable v1 user-lane covenant continuation

The prior contextual script lane deliberately accepted only native, gas-free transactions. This is a true parity gap: stable v2.3.0 isolation accepts ordinary v1 user lanes of four namespace bytes followed by sixteen zero bytes, and permits gas on non-system lanes. After isolation, its populated UTXO validator checks the same maturity, amounts, mass, sequence, covenant group and script rules for those transactions.

This narrow Blood source overlay removes the artificial native/gas-only cap in a separate context namespace, retains the actual isolation check and non-coinbase boundary, and reuses the already verified Blood covenant and script implementations. It does not change earlier modules. The new review runs every input with its own compute budget, reports fee, storage mass and actual ordered continuation groups, and derives each input's ALL signature hash from the exact populated transaction. Explicit output authorizing indices, input/output covenant groups, payload and gas are checked by whole scripts, not inferred from caller verdicts. Nothing is signed.

The source-pinned Rust oracle compiles the reference gas/subnetwork/version checks, v1 commitment checks, actual CovenantsContext.from_tx, five lane/payload/input-index opcodes, prior nine covenant introspection bodies, resource-meter methods, compute allowance and storage-mass formula. A bounded literal-push/program harness exercises this actual code for two-input continuation programs. An independent, separately compiled Rust hash oracle calls the actual pinned Schnorr/ECDSA hash functions against the same v1 transactions using OpenSSL public crypto. It is not a full Kaspa node runtime or script engine comparison.

The fixture corpus is synthetic structured content, not a mined user-lane transaction. It includes valid lane namespaces and gas, maximum unsigned gas's signed opcode representation, empty payload, exact payload/subnet/gas mismatches, output authorization, invalid system gas and namespace tail, and one insufficient input budget that cannot borrow another input's allowance. Missing/ambiguous previous outputs, uncertain activation and wrong mass refuse. The real captured TN10 body regression remains unresolved; the output is content-only and does not grant accepted-past or live authority, spend, mutate state or contact peers.

Run in the complete blood-port tree with prior sibling source files:

    python3 verify.py --upstream /path/to/pinned/kaspa-v2.3.0 --native

Requires Blood 0.0.22, Rust 1.95.0, Clang/LLD and OpenSSL; official source checkout at 2607c4629fe3eddad4e957247c6955358fc96e04. Only the isolated temporary stage receives the generated source. Existing input/view/size bounds still apply. The new ordinary user-lane branch is not wired into authoritative node acceptance; authenticated previous-output and activation issuers, broader interpreter coverage, complete node sync and native integration remain prerequisites.
