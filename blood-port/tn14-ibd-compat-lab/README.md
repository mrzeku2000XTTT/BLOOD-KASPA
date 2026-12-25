# Testnet 14 ordinary IBD extension: pruning-point UTXO range

An **offline protocol component** for the native Blood port. This handles canonical v12 request field 74 (RequestPruningPointUtxoRange) and validates the projected ordering of reply keys. It is distinct from the version handshake, QuHash commitment algorithms and proof validation.

The v12 client requests an inclusive 32-byte transaction-ID prefix and an optional exclusive upper prefix at a particular pruning point. Across chunks the sort key is the transaction ID followed by the **little-endian** four-byte output index: for one transaction, index **256 sorts before 1**. A duplicate spanning two different chunks must still fail. The last of 128 high-seven-bit buckets has no upper prefix.

* `open` parses a canonical unrouted bytestring produced by the pinned protocol, requires the explicit network name `kaspa-testnet-14`, selected protocol 12 and the exact expected pruning point. Selected version and expected point are caller context; they are not cryptographic proof or peer authentication.
* `accept_keys` consumes one chunk's ordered outpoint-key projections, checks fixed width, lower/upper bounds, duplicates and order across calls. Max 1,000 records per chunk; every 99th accepted chunk returns credit due, including a terminal empty chunk at that boundary. A chunk after an empty one is rejected. The cursor retains only the last key and bounded counters; an error makes it terminal.
* `end` accepts only the matching point and exact un-routed field 34 Done. Reaching FinishedEvidence grants **no** import, sync or chain authority. No peer contact, runtime callbacks, funded wallet, proof, root comparison or database changes are involved.
* The previously merged TN10 session's 99-chunk cadence remains unchanged. Its MuHash import and v10/v11 envelope allow-list are deliberately **not** reused as authority for a v12 QuHash range. This package is not wired to a peer dispatcher. It accepts only the canonical field order and un-routed envelope emitted by this v12 client, not every semantically legal protobuf representation.
* The rows passed to `accept_keys` are not raw field-25 protobuf decoding: actual record decoding and authentication, coverage over all ranges, QuHash import and independent node integration remain open.

## Reproduce

Using Blood 0.0.22 (native Clang configured), rustc, protoc, and the pinned official v2.3.0-tn14.1 source checkout:

    python3 blood-port/tn14-ibd-compat-lab/verify.py /path/to/rusty-kaspa

The harness verifies five official source-file SHA-256 values before using them. It compiles unchanged `bucket_prefix` and `QuHashUtxoWindow::receive_chunk` bodies from [the official v12 client's IBD implementation](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/protocol/flows/src/ibd/quhash.rs), then uses the release's actual protobuf schema to generate every bucket request. Boundary and rejection tests include sizes 1,000/1,001, an empty terminal credit at 99, cross-chunk duplicate keys, end exclusivity, a changed point and foreign-network/protocol refusal. Rust is a test oracle, not production code inside Blood.
