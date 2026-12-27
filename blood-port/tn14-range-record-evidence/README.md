# Optional TN14 range record evidence, raw field 25 (offline only)

Reference: official Rusty Kaspa v2.3.0-tn14.1, e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff. Depends on the separately tested tn14-offline-range-dispatch lab. Not linked into stable TN10.

The adapter reuses the existing Blood envelope parser, UTXO chunk decoder, and record type with narrow zero-capability package manifests (no persistence or other runtime). It receives canonical unrouted field-25 envelopes, validates fields/lengths before cursor updates, derives the real transaction-id + 4 little-endian index bytes from decoded records, poisons on errors/duplicates/range mismatch, and refuses every import or current authority request even after field-34 completion. It exposes record observations, not accepted chain state. Honest cap: inherited 2MiB payload and 65,536-byte script ceiling are lab limits tighter than the official 40MiB P2P maximum; canonical encoding only, not every legal protobuf spelling.

Five synthetic rows (zero/default fields, max uint32/u64, versions 0/1/7/65535, variable scripts, present-zero covenant distinct from absent, plus present-nonzero covenant) have every field checked. Compiled actual upstream conversion methods on isolated model types, including reverse conversion, then used protoc with exact official schemas. Original wRPC model Serializer methods and original ScriptPublicKey Borsh serializer are executed with actual pinned Borsh 1.8.1 and original workflow-serializer 0.19.0 store macro. No full upstream daemon or complete wRPC frame/client. Ten binary model payloads are compared exactly. No cryptanalytic work or real user data.

20 independent Blood tests in each engine cover malformed data, routing, out-of-scope ordering, duplicates, terminal failures, 1001-row rejection and a real 99-message credit boundary with terminal empty chunk. Checked byte-level canonicalization; check and zero lint. Raw field-25 rows are still unauthenticated evidence, not authentic range coverage, QuHash root comparison or a network-synchronization decision. No public P2P traffic or state writes.

Reproduce Blood:
    python3 blood-port/tn14-range-record-evidence/test.py --repo . --blood /absolute/path/to/blood

Prerequisites: previously accepted opt-in range lab; or pass --range-package /path/to/prior/lab. Blood 0.0.22 + native C toolchain. Every reused source hash is pinned. For maximal isolation wrap with Linux unshare --user --map-root-user --net --pid --fork --kill-child=KILL.

Rebuild independent reference from the already retrieved official source tree and checksum-pinned public crates:
    python3 blood-port/tn14-range-record-evidence/verify_reference.py --upstream /pinned/e14645cb --borsh-crate /pins/borsh-1.8.1.crate --workflow-crate /pins/workflow-serializer-0.19.0.crate --rustc /path/to/rustc --protoc /path/to/protoc

The reference extracts and checks exact function bodies and recomputes the output and canonical official frames. Remaining negative cases are supplied in fixtures.json; the 1001-row and credit cases are constructed at test runtime.
