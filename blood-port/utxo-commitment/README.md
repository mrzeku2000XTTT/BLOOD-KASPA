# MuHash3072 UTXO commitment (Blood)

Offline public-data UTXO commitment compatible with the pinned Rusty Kaspa
v2.3.0 algorithms on tested vectors. This is not a wallet, signature tool,
UTXO authorization check, complete node, stable-storage engine, or
independent chain-state validation.

## Exact source anchors

All relative to the pinned Rusty Kaspa v2.3.0 checkout:

- `crypto/muhash/src/lib.rs` — `MuHash` numerator and denominator,
  `add_element`, `remove_element`, `combine`, `serialize`,
  `deserialize`, `finalize`, `data_to_element`, public test vectors.
- `crypto/muhash/src/u3072.rs` — field modulus 2^3072 − 1103717,
  canonical overflow rejection, inverse convention for zero,
  multiplication and normalization.
- `crypto/hashes/src/hashers.rs` — keyed BLAKE2b with 32-byte digest
  and literal public MuHashElement / MuHashFinalize domains.
- `consensus/core/src/muhash.rs` — `write_utxo` and
  `MuHashExtensions` transaction/outpoint entry preimage.
- `consensus/core/src/hashing/mod.rs` — `write_bool`,
  `write_len`, `write_var_bytes` (LE u64 byte length).
- `utxo-state` — prior actual Blood bounded logical state validation.

## Implementation

- The field holds exact nonnegative 3072-bit residues via Blood
  `std.bigint.BigInt`. Products are bounded to at most 6144 bits;
  pseudo-Mersenne reduction repeatedly folds high bits with
  2^3072 ≡ 1103717 (mod p), then subtracts p if needed. Normalization
  computes a binary modular inverse with coefficients in [0,p), a
  finite 24,576-step guard, and explicitly verifies a nonzero
  denominator's inverse. Every even shift reduces the bit length of a
  positive working operand; an odd-odd subtraction makes it even and
  cannot be repeated without a shift, so this guard is conservative.
  It reproduces the pinned implementation's inverse(0)=0 convention.
  Since only public values are used, constant-time operation is not
  claimed or required by this implementation.
- Element expansion uses actual Blood standard-library
  `blake2b_keyed_into` with the literal public MuHashElement domain,
  followed by actual `chacha20_block` invocations for counters 0–5
  with zero nonce. In that range Rand ChaCha20Rng's original
  counter/stream layout at zero stream ID equals IETF ChaCha20's
  state, producing the same 384 bytes. The independent Python oracle and
  upstream fixture hashes directly verify this detail. This is public
  deterministic expansion, not secret-key encryption.
- `empty`, `insert`, `remove`, `combine`, `serialize`,
  `deserialize`, and `finalize` are functional (immutable inputs).
  Raw `MuHash` is an algebraic multiset; removal of a never-added element
  is allowed by design and is **not** evidence of a valid UTXO spend.
  Serialization normalizes to 384 LE bytes without mutating the caller;
  deserialization requires exactly 384 bytes below p, including accepted
  zero per upstream. Finalized digest is 32 bytes using the public
  MuHashFinalize domain.
- `utxo_bytes` is the **consensus commitment preimage, not the DB
  key/value encoding**. Its exact layout is raw 32-byte txid, full LE
  u32 index, LE u64 DAA score, LE u64 amount, one-byte coinbase bool,
  LE u16 script version, LE u64 script count, script bytes, followed by
  raw 32-byte covenant ID only if present (no tag, no length).
  `insert_utxo` / `remove_utxo` and `update` consume these bytes.
- `from_rows` constructs a private `Committed` state and accumulator
  together using actual prior `kaspa.utxostate.from_rows`. `apply` and
  `revert` first call the actual immutable logical diff state transition
  (full old-row equality, uniqueness, presence, replacement), then
  perform incremental commitment updates; no partial state on failure.
  `current` exposes a state copy, `accumulator` a copy of the raw
  rolling hash, and `root` the final digest. This avoids conflating raw
  multiset algebra with set membership or validation.

## Reproduce verification

```sh
mkdir -p /path/to/workspace-scratch/muhash-tests
export TMPDIR=/path/to/workspace-scratch/muhash-tests
python generate_fixtures.py
python run_tests.py /path/to/blood vm
# Configure the verified LLVM 19 native stage / BLOOD_CC as needed.
python run_tests.py /path/to/blood native
```

Harness stages the unchanged prior UTXO state source in a declared temporary
offline workspace, checks copied bytes, prints SHA-256, and performs
`blood check`, tests, and `blood lint adapter`.

Independent Python standard-library oracle uses Python exact integers
(`pow(d, -1, p)` for inverse), standard-library BLAKE2b and separately
implemented standard ChaCha20 round arithmetic. It parses the actual
upstream static tests and verifies all 3 standalone and 3 cumulative
hashes, EMPTY_MUHASH, precomputed signed-multiset hash, exact 384-byte
serialized answer, and emits additional UTXO preimage/field/stream/root
fixtures. No private inputs or data obtained from live nodes. Only public
vectors and invented test records are used.

Blood test suite covers empty, exact upstream vectors, additive and reverse
rolling behavior, order/combine, negative multiset, serialized
restore/bounds/zero, independently calculated product & inverse, complete
UTXO preimage with long script and optional covenant, incremental typed
UTXO apply/revert versus whole-state rebuild and Python expected roots,
and duplicate/missing/mismatched logical records. Initially combining
multiple inverse operations in one VM test exceeded its default 64 MiB
allocation cap; split those independent normalization assertions into
separate tests without raising the VM limit. This is evidence of a real
performance limitation, not a numerical mismatch.
Final verification: **10/10 VM and 10/10 native tests passed**; check and lint clean.

## Boundaries and next steps

- Raw input bound 65,631 bytes (63-byte fixed preimage + 65,536 script
  bytes + 32 optional covenant), inherited 1,024-row state cap and
  256 rows per diff side; serialized diff payload additionally bounded
  to 8 MiB. These are laboratory bounds, not consensus parameters.
- Exact but slower BigInt field operations, especially binary inverse.
  Full upper-bound state/repeated normalization performance under the
  default VM budget is not established. Native verification uses the
  same Blood source, no Rust or external process at runtime.
- No direct storage integration, no node-level acceptance/authorization
  or independently proven state data, no MuHash snapshot trust/admission,
  no pruning or database migration, and no actual coins moved. Caller
  must supply independently validated consensus state and context. A
  test match does not establish mainnet-safe node readiness.
