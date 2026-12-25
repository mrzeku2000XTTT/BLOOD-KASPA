# v0.10 public script hashes and transaction signature digests

Actual Blood computation of the five pinned Rusty Kaspa 2.3.0 script hash
operations and v0/v1 **transaction signature-hash preimage/digest** rules.
Offline public/synthetic data only. There are no private keys, signatures
created or verified, wallets, real UTXO queries or broadcasts. This is a
separate primitive package; it does not change or yet integrate with the
bounded script-validation interpreter.

## Reference and API

- [Script crypto opcodes and pricing](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/opcodes/mod.rs)
- [Pushed-byte meter](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/runtime_resource_meter.rs)
- [Signature hash preimage and 34 known answers](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/sighash.rs)
- [Allowed hash types](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/hashing/sighash_type.rs)
- [Hash domains](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/hashes/src/hashers.rs)
- [Script reference corpus with keyed BLAKE2b/BLAKE3 cases](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/test-data/script_tests.json)

### Hash stack step

`hash_step(code,stack,remaining_units)` processes exactly one supported
opcode using the pinned Blood standard library's public hash functions:

| Opcode | Operation | Hash consumption (per data byte) |
|---|---|---:|
| 0xa7 | BLAKE2b-256 keyed | 2 |
| 0xa8 | SHA-256 | 1 |
| 0xaa | BLAKE2b-256 | 2 |
| 0xd9 | BLAKE3-256 | 1 |
| 0xda | BLAKE3-256 keyed | 1 |

It consumes top data, or top data followed by key (key is on stack top);
the 32-byte digest replaces consumed operands, preserving deeper stack
items. The public fixture's keyed-hash data is not wallet or signing-key
material. BLAKE2b keyed accepts 0..64 public key bytes; empty is the same
as unkeyed; BLAKE3 keyed requires exactly 32. Meter checks the hash charge
before computing and the newly-pushed digest charge (32 units) afterwards.
Bounds align with the previous laboratory interpreter: 244 combined data
items passed as one stack, <=131,072 bytes/item, <=1,048,576 total stack
bytes. This is a stack-step adapter, not an entire script engine: caller
must supply and account for actual remaining budget and own context.
Hash backend failure, unsupported opcode and bounds return typed errors.

### Signature hash calculation, not signing

`DigestTx` is a separate typed projection of the fields consumed by the
reference digest function: actual input outpoint/sequence and commitment
tag plus supplied populated UTXO script/version/amount, output
value/script/version/covenant option, transaction version, lock time,
subnetwork, gas and payload. Signature script bytes, storage mass commitment
and stored transaction ID are deliberately absent because the reference
signature hash does not commit them. This projection is not a checked
transaction or a trusted UTXO. The function supports 0 and 1 exactly and
recognizes only 1, 2, 4, 129, 130, 132.

`signature_preimage(tx,index,type)` returns exact canonical bytes, using
the reference rules for zero hash vs keyed component hash under ALL, NONE,
SINGLE, and ANYONECANPAY combinations. It preserves input order, hashes the
specific populated spent script and amount, omits sigops fields in v1,
commits v1 covenant bindings, preserves the no-corresponding-output SINGLE
zero, native-empty-payload special case, version, index, lock time, subnet,
gas and mode. `schnorr_digest` is BLAKE2b-256 keyed with the fixed public
domain TransactionSigningHash; `ecdsa_digest` wraps it with SHA-256 of
the SHA-256 ECDSA domain plus the Schnorr digest (one prefix digest, not a
double-tag construction).

These pure digest APIs do not execute signature verification, signing,
script policy, header activation or isolation. Some pinned reference
fixtures intentionally change input commit tags and subnet fields to check
hash sensitivity without representing an admissible transaction. The
digest functions reproduce reference computation independently of such
validation. Bounds: <=128 inputs/outputs, in-range input index,
<=65536 per script/payload, <=1MiB aggregate projection. Component hash
input bounds prevent excessive serialization.

## Evidence

7 direct test groups cover pinned opcode short/empty/binary known answers,
BLAKE2b keyed and BLAKE3 keyed fixture values and key-length rejection,
meter stage limits, stack prefix/operand behavior, base signature digest
and every allowed/rejected mode byte. The generator
`generate_digest_vectors.py` reads all 34 actual Rust known-answer
signature fixture definitions, independently computes every preimage using
Python struct packing and hashlib, **checks all computed digest results
against the pinned Rust expected values before generating Blood tests**,
and generates 6 synthetic v1 covenant and exact-integer cases. Every generated
test compares complete Blood preimage and Schnorr digest with independent
expected bytes, plus ECDSA wrapper calculated by Python. This is not a
fresh execution of the Rust node or signature verifier.

Source sighash.rs SHA-256:
b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba.
Generated digest fixture SHA-256:
be1226938b397f7d16d081bff3d7e1805a72894b67699c8f418ccd0f4d11ec3a
(re-generated byte-identically).

Also imported [official BLAKE3 1.8.3 test vectors](https://github.com/BLAKE3-team/BLAKE3/blob/1.8.3/test_vectors/test_vectors.json)
matching pinned Rust dependency 1.8.3. 35 lengths from 0 to 102,400,
with data repeating bytes 0..250 and the upstream public 32-byte fixture
key; compare the first 32 bytes of each upstream unkeyed and keyed expected
output. The usual VM suite uses 34 lengths (68 digest comparisons).
One official length-102,400 test was initially attempted on VM and refused
because the VM's 64 MiB work-byte cap was exhausted. It is kept as an explicit
native-only vector instead of marking it a VM pass.

Reproduce with pinned Blood 0.0.22 and Clang (native tested with 19.1.7):

```sh
python3 generate_digest_vectors.py
./test.sh
./test.sh --native
```

**Final execution:** VM 81/81 and native Linux 82/82, both no failure,
skips or refusals in their declared lanes; check OK and lint 0 after both.
The earlier explicit VM attempt at the longest case was refused as stated.

Fresh scratch and no verdict-cache reuse; TMPDIR can be placed on a volume
with enough temporary space. Native-only vector is staged in native mode.
Blood's bundled crypto libraries remain pre-alpha and unaudited. These
public fixtures cannot establish constant-time or production security.

## Outstanding

Full script interpreter integration, all contextual opcodes, Schnorr/ECDSA
signature verification, actual pinned Rust differential execution, native
and VM/WASM cross-platform coverage, protocol state/UTXO validation, and
security audit. Neither this package nor any passed digest test can sign,
validate or broadcast a real transaction.
