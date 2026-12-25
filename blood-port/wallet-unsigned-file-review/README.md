# Blood unsigned PSKB file import, export and rooted review

Offline, public archive fixture-only Wallet PSKB handling in Blood 0.0.22. This implements a strict unsigned subset of the pinned Kaspa PSKB transport and deterministic signature-preimage **review**, not a signer. No keys, ownership claims, partial signature handling, wallet connection, current acceptance, network transactions or broadcasting. The archived personal checkpoint supplied by the user is not used.

## Pinned transport scope

Rusty Kaspa's [`Bundle::serialize`](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/pskt/src/bundle.rs) emits `PSKB` followed by lowercase hex of compact `serde_json::to_string` over a JSON array of PSKT inner objects. This package uses the exact pinned v2.3.0 field order and names, with deliberately narrower canonical accepted shape:

- Exactly one PSKT in the PSKB bundle. PSKT version 1; transaction version 0; native subnet, no payload, gas or lock time. No covenant or context-free import authority.
- `fallbackLockTime:null`, both modifiable flags false, counts exactly matching 1–128 inputs and 1–2 outputs, empty xpubs/proprietaries and required claimed transaction ID. PSKB itself does not carry a trusted archive root or network identity; the caller must independently supply the matching authenticated archive snapshot at review time.
- Every input includes a version-zero spent-script record with exact public previous outpoint, amount, accepting DAA and coinbase flag; `covenantId:null`, explicit sequence 0, `minTime:null`, empty partial signatures and derivations, `finalScriptSig:null`, no redeem script, and `sigOpCount:1`. Only `sighashType:1` (ALL, without ANYONECANPAY) is accepted. Supported review inputs are canonical standard Schnorr P2PK.
- Output compact script is hex of two big-endian version bytes plus script, consistent with pinned serde `ScriptPublicKey`. Only version zero, standard explicitly expected recipient/change, no covenant, redeem script, derivations, proprietary/unknown fields.
- Strict fixed-order parser rejects unknown/duplicate/reordered keys, alternate numeric spellings, overflow, malformed hex, multiple or missing maps, empty bundles, count mismatches, wrong modes and every signature-containing field. This is an intentional restricted parser, not general JSON/PSKB interoperability. The file layer accepts at most 262,144 transport bytes and at most one final LF. There is no checksum in Rust PSKB itself; the root, expected transaction ID, script and amount checks must not be skipped.

A parsed `Packet` and `inspect` output are explicitly *untrusted content*, never an authenticated record or evidence of ownership. Packet and Reviewed internals are sealed from external packages. An inspected claimed transaction ID alone is not a review.

## Rooted unsigned review

`review_packet` takes independently sealed original archival `Bound` + `FullState`, a validated watch-only token, and explicit recipient, amount, watched change address, exact fee and fee ceiling. It re-proves every input from the actual complete archive root, compares file claims byte-for-byte to authenticated records, rejects duplicate/missing records, validates script, both SDK-display and archived consensus maturity, verifies watch script membership and watched change, enforces all output amounts and exact fee, signed-size/dust/mass policy, and calculates actual historical storage mass. A newly rebuilt empty-signature v0 transaction must reproduce the packet's claimed ID. The earlier rooted RPC economics review independently checks value conservation, historical maturity, sequence and mass; it must remain unsigned and non-live.

Only after all validations does Blood emit the per-input public, exact `SIGHASH_ALL` preimage and Schnorr digest using the verified pinned signature-hash implementation. It does not invoke the signature verifier or any signer. All fee, change, recipient and input commitments are explicit. The output labels archive row, root, block ID, canonical unsigned transaction bytes, unsigned full hash, each input and output, fee, exact preimages and digests. It always marks signatures, ownership, current spendability and live admission false.

`review_export` accepts only the earlier canonical unsigned `Draft` and reconstructs every PSKB UTXO field from that same actual root, not caller assertions. Its import round trip must produce the exact original unsigned byte serialization including historical mass. Blood file review is deliberately separate from the read-only watch-list planner. No source edits to earlier packages.

## Executable commands

```
inspect <pskb-file>
export-archive <existing-archive-prefix> <4996|5000> <watch-token> <recipient> <watched-change> <amount-sompi> <fee-sompi> <fee-ceiling-sompi> <canonical-hex-file>
review-archive <existing-archive-prefix> <4996|5000> <watch-token> <recipient> <watched-change> <amount-sompi> <fee-sompi> <fee-ceiling-sompi> <unsigned-pskb-file>
```

Export writes only PSKB on stdout; caller may save the captured output in a new file. No implicit file creation/overwrite by the CLI. Review uses bounded regular-file nofollow reads and existing public reference disk witnesses only. Missing/corrupt state, any unsupported scope, invalid/unavailable input, policy mismatch or file error returns exit 2 without a partial result. `current-review`, `sign` and `broadcast` refuse. The previous `wallet-watch-unsigned` command separately proves true current-node genesis/partial availability and refuses current drafts; this package has **no current state issuer** even if a caller provides a PSKB.

## Reproduce

```sh
python3 blood-port/cli-replay/fetch_public_corpus.py
python3 blood-port/historical-indexed-state-replay/materialize.py
python3 blood-port/wallet-unsigned-file-review/generate.py --check
# Blood 0.0.22 and verified native LLVM 19 toolchain available; set a large disk-backed TMPDIR.
bash blood-port/wallet-unsigned-file-review/test.sh
```

`generate.py` independently serializes pinned Rust field layout, locates exact UTXOs against original public archive source receipts, computes all public signature preimages and BLAKE2b-256 domain digests in Python, and regenerates frozen bytes/tests. It pins primary source hashes and reuses earlier verified source/witness helpers. The `test.sh` runner stages those prior original fixture dependencies without copying upstream Rust or generated large fixture binaries into this package. It builds an isolated test-only archive state writer separately from the read-only CLI. See `VERIFICATION.md` for actual process evidence and unverified scope.

## Primary source and honest limits

[PSKT](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/pskt/src/pskt.rs), [Global](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/pskt/src/global.rs), [Input](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/pskt/src/input.rs), [Output](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/pskt/src/output.rs), [UTXO serde](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/utxo/utxo_entry.rs), [ScriptPublicKey serde](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/tx/script_public_key.rs), and [signature hash](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/sighash.rs) are pinned byte-for-byte in the manifest, together with related serialization and hash helpers. Exact field layout and independent calculations are compared to executed Blood; **the Rust SDK PSKB serializer/deserializer executable was not run**. This package does not claim full SDK interoperability, arbitrary serde field order/unknown fields, PSKT combiners/updaters/signers/finalizers, PSKT v0/v2 or tx version 1, covenant or multisig support, non-empty signature scripts, actual spendability, consensus acceptance, or a complete wallet. The public historical fixtures cannot authorize current use. The file transport itself carries no trusted root, user intent or approval; independent exact policy and archive authority must be supplied afresh for review.
