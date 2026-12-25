# Offline native Blood peer block-body transport

Pinned Rusty Kaspa v2.3.0 structural conversion of `TransactionMessage`, nonempty `BlockBodyMessage`, and full `BlockMessage`. Outputs typed transactions, canonical consensus hash preimages, public full transaction hashes and IDs, and ordered transaction hash Merkle roots. Full block conversion **requires** the exact computed body hash Merkle root to equal the decoded header's committed root. It also returns the finalized canonical header and BlockHash.

This is a bounded transport/hash-link witness, **not** a valid block, accepted transaction, IBD state machine, P2P node or full Kaspa implementation. It does not interpret scripts, validate signatures, prove PoW/DAG state, validate UTXOs, evaluate consensus mass, sign or relay anything, access keys, or create live network connections.

## Protocol grounding

- [Pinned p2p.proto](../../protocol/p2p/proto/p2p.proto): TransactionMessage fields version=1, inputs=2, outputs=3, lockTime=4, subnetworkId=5, gas=6, payload=8, storage_mass=9. TransactionInput includes exactly previousOutpoint, signatureScript, sequence, compute_commit. ScriptPublicKey version and outpoint index are separately width-checked. BlockMessage is header=1, transactions=2; BlockBodyMessage repeats transactions at field 1.
- [Pinned messages.proto](../../protocol/p2p/proto/messages.proto): envelope tags Block=2, Transaction=3, IbdBlock=13 and BlockBody=57; callers must extract the nested opaque message body using peer-message-stream. This module does not consume gRPC records itself.
- [Pinned tx conversion](../../protocol/p2p/src/convert/tx.rs): required nested subnetwork ID (20 bytes), outpoint transaction ID (32 bytes), ScriptPublicKey (even if empty); v0 compute_commit is u8 SigopCount, v1 is u16 ComputeBudget. Raw-wire size limit here is at most 1 MiB per transaction. 
- [Pinned block conversion](../../protocol/p2p/src/convert/block.rs): 2 MiB body encoded-size ceiling and mandatory header. The lab bounds actual received bytes (not Prost re-serialized length); that is conservative. The full-block outer message is additionally limited to 22 MiB including wrappers, with the header decoder's own 20 MiB limit.
- [Pinned canonical hash](../../consensus/core/src/hashing/tx.rs), [Merkle](../../consensus/core/src/merkle.rs), [Merkle implementation](../../crypto/merkle/src/lib.rs), [genesis constants](../../consensus/core/src/config/genesis.rs), [empty MuHash](../../crypto/muhash/src/lib.rs). Full hash includes storage mass only for positive v0 commitments, always for v1. Both version-specific IDs exclude commitment/signature data per their original routines. Merkle leaves use **full transaction hash**, preserving block order (not txid); odd branches use the zero digest on the right.

## APIs and limitations

- `decode_transaction(nested_bytes)` returns `TxWitness { tx, canonical, full_hash, id }` for v0 or v1, no covenant-bound outputs. The exact prior transaction-codec preimage/hash implementations are reused.
- `decode_body(nested_bytes)` returns `BodyWitness { transactions, hash_merkle_root }`. `matches_body_root(nested_bytes, expected_root)` requires independently supplied exact 32-byte root. No trust is inferred from a root computed from untrusted data.
- `decode_block(nested_bytes)` returns `BlockWitness { header, body }` only after a nonempty body binds to the header root; header wire conversion and hashing reuse the exact preceding peer-header-transport and header-parser implementations. Matching roots **do not** establish consensus validity.
- Known fields may be reordered (including version after inputs). Proto3 omitted scalars/bytes represent their defined defaults; mandatory nested fields are required. The decoder fails closed for a projected or missing mandatory field, wrong wire type, duplicate scalar/nested singular, non-minimal/overflowing varint, unknown fields, truncation and alternative nested hash/subnet encodings. If historical REST mass is missing, no stored commitment can be inferred; tested negative candidates don't match the published full hash. Require a separate expected root or hash witness for evidence of completeness.
- Deliberate strict subset: reject versions other than 0/1; reject any covenant tag including v0, even though Rust ignores v0 covenant metadata. v1 covenant-bearing transactions are unsupported and therefore cannot appear in accepted body witnesses. Empty transaction lists are refused here, even though the raw Rust wire conversion can construct one. No outgoing protobuf serializer.
- Conservative additional lab limits: 128 inputs and 128 outputs per transaction; script bytes <= 8192; payload <= 65536; 128 transactions per body; aggregate canonical body <= 1 MiB (candidate preimage allocated temporarily before the aggregate check). These are lab constraints, not complete consensus policy. The upstream public TN10 archive contained 110 transactions with 96 covenant transactions omitted, so the actual archived block cannot be reconstructed by this subset.
- Nested workspace includes 13 byte-identical dependency source files from transaction-codec, merkle, peer-header-transport and header-parser. `SNAPSHOTS.sha256` records exact equality; `verify_block.py` rechecks provenance. No prior modules edited; all packages are capability-free.

## Reproduce offline

From the directory containing `workspace.blood`, with verified Blood 0.0.22:
```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_block.py --protoc /absolute/path/to/protoc --blood /absolute/path/to/blood
# Add --native with a supported native compiler/linker configured.
# Use --write-fixtures only when intentionally regenerating source-contained fixtures.
```

Use TMPDIR within accessible project scratch and an isolated Blood DB. No network is needed; no Python runtime dependency in the Blood implementation. Script independently reconstructs consensus preimages from pinned source/public fixture archive using Python struct/int-to-bytes/hashlib keyed BLAKE2b, computes hash-tree parents independently, and serializes wire bytes using original protobuf schema via protoc. V1 ID expected outputs come from the published archived transaction IDs, cross-checked against the prior independent BLAKE3 oracle receipt; synthetic v1 maxima exercise preimages/full hash but do not claim new independent v1 ID coverage.

## Verified evidence

Executed with verified Blood 0.0.22, libprotoc 3.13.0, staged Clang 19. Uncached check OK; lint **0**; **43/43 VM and 43/43 native tests passed**, comprising 9 static structural tests and 34 protoc-derived tests.

- Full public **TN10 genesis BlockMessage** produced directly from pinned Rust genesis values and public payload, verifies transaction full hash / header Merkle root `17341408a5724556504df4d6cf515cbfbb220430dc451c743c22d5e911720c2a` and published header BlockHash `f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`. This is not fresh network verification.
- 14 previously archived public TN10 transaction objects converted via protoc; 14 IDs match the archive, 11 complete full hashes match. Six independent negative candidate cases for three REST-projected v0 transactions show neither zero nor REST-reported mass reproduces the published full hash; body root comparison also rejects the published digest. No inferred missing storage values.
- Three hash-complete public specimens combined in a clearly **synthetic** body, tested against an independent BLAKE2b Merkle calculation including the odd right-zero branch and reversed-order mismatch. A synthetic complete block header with the corresponding root passes; altered root refuses. Neither is the live 110-transaction block.
- Version 0/1 scalar-width maximum and nonzero explicit mass cases, malformed or unsupported protoc messages (missing required nested fields, short IDs, out-of-range signature-operation counts/compute budgets and script version, unsupported version, covenants), static nonminimal/truncated varints and length bounds, missing bodies/headers and strict duplicate fields.
