# TN14 OpSigHash: actual bound digest operation

Separate Testnet 14 prerelease experiment, pinned official Rusty Kaspa
v2.3.0-tn14.1 commit `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`.
This is one real independent Blood script-step implementation, not a PQ
signature verification algorithm, complete interpreter, signing API, or
network admission verdict.

The official `OpSigHash` (0xdc) extracts exactly one raw flag byte,
requires an active transaction-input context, and pushes the same
32-byte digest as the Schnorr signature-check path. The digest is not
new PQ algorithm-specific hashing. The official TN14
`consensus/core/src/hashing/sighash.rs` is byte-for-byte identical to
the previously pinned v2.3.0 source (Git blob
`e7dd1464a1cb6a89edc313a94018b11a194d9646`). This package directly composes
the existing Blood transaction codec, preflight PQ gate, and native
Blood digest implementation; no Rust dependency in the runtime.

## Scope

`kaspa.tn14_pq_sighash.step(enabled, context, stack, remaining_units)`
requires a decoded active operation. It checks activation, supplied
input context/stack, six permitted flag values, and exact canonical
v0/v1 transaction hash-preimage bytes using the existing public parser
and roundtrip. It binds every prior output to the corresponding input
outpoint by exact 32-byte ID and u32 index, rejects duplicate input
outpoints, invalid input index, missing/mismatched rows and unsupported
canonical data. It derives the input fields from parsed bytes, not a
caller-supplied digest. The existing narrow canonical parser excludes
covenants, so this operation refuses such unsupported input rather than
making up a digest. The supplied prior-output amounts/scripts must be
authenticated by a future independently validated UTXO view; no such
authority is asserted here. These are local API shape and diagnostic
boundaries, not new Kaspa consensus rules.

The original hash implementation is reused unchanged (incl. v0 sigops,
v1 compute-budget omission, subnetwork payload, outpoint and output
selection). A successful local step replaces the top raw flag with the
actual digest, preserving lower stack items, and records the real
32-byte standard push charge. Rejection gives no partially mutated
stack. The outer interpreter still owns active branch, total stack size,
resource consumption, opcode count, and transaction validation decisions.
No signatures generated or accepted, no fake positive verification, no
keys or funds involved.

## Exact reference verification

The offline fixture models the published upstream `test_sighash_opcode_matches_checksig_for_each_flag`
two-input, two-output transaction shape and adds three independent
typed fixture variations. Fixed v0/v1 inputs exercise all six flags at
both indices, changed spent script/amount, absent SINGLE output, nonnative
payload serialization, and changed sequence/locktime/output. The oracle
extracts and compiles the actual pinned Rust opcode body, flag decoder,
signature-hash methods and canonical integer/length writers. Minimal
typed fixtures and no-cache implementation provide only the surrounding
context. Rust's test-only hash adapter uses OpenSSL BLAKE2BMAC with
the exact pinned *public* key and output length; independent Python
hashlib preimage/digest calculations cross-check each Rust output.
No Rust daemon or full script engine build is claimed.

Reproduce offline with Blood 0.0.22, Rust 1.95.0, OpenSSL 3.5 supporting
BLAKE2BMAC, Clang for native tests. The harness verifies these exact
source hashes using SHA-256 before compiling:

| Official path | Local basename | SHA256 |
|---|---|---|
| consensus/core/src/hashing/sighash.rs | sighash.rs | b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba |
| consensus/core/src/hashing/mod.rs | hashing-mod.rs | dd044bbd2f7414b123dbee4c0bb91d7f0e002095a2cd272a8357ce9c759a25e4 |
| consensus/core/src/hashing/sighash_type.rs | sighash_type.rs | 5ecfca02a95bac103f108fb5633453b98695f269f2bc491383abb0e21aa76916 |
| crypto/txscript/src/opcodes/mod.rs | mod.rs | 6b0d07414a159e290b6dcd7c384b22bf8b6e82ed289a11dcf34e6b0686206bdb |
| crypto/hashes/src/hashers.rs | hashers.rs | b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce |

    python3 -B verify.py --sighash-sources /local/hash/source \
      --opcode-sources /local/opcode/source --hashers /local/hashers.rs --native

All generated inputs, compile files and oracle executables are temporary.
No network, mainnet state, mining, signer, secrets, funds or transaction
broadcast. Existing TN10 script execution and public node remain unchanged.
