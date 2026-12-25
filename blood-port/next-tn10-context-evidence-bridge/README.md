# Native UTXO content to actual bounded transaction-context review

Stable TN10 development target remains pinned Rusty Kaspa v2.3.0
commit `2607c4629fe3eddad4e957247c6955358fc96e04`. This lane
demonstrates a genuine source-bound historical accepted-past input and
transaction verification while explicitly preserving the lack of current
TN10 authenticated state. No current candidate acceptance, snapshot import,
signing, network, mining or funds.

## Two separate profile/authority paths

`wait_current(header, id, body)` invokes the actual original body isolation
and immutable transaction roster module. Every input remains unresolved
for authenticated current accepted-past. No historical fixture state is
ever supplied to the current candidate.

`verify_point602(header, body, frames)` is fixed strictly to the original
archived Custom450 Devnet skip-PoW normalized fixture, point602, DAA601,
original exact header hash
`7ddaaf364afb5815425ecf163fd60d25bc6f78570e386b66110c725607d5808c`.
The body must reproduce the original Merkle commitment and consist of
the actual coinbase plus one ordinary native v0 P2PK transaction with
zero absolute lock time. The exact previous outpoint comes from the
original canonical transaction. The prior proof-input stage recomputes
the entire original 987-row reconstructed archive MuHash and selects that
outpoint internally. No user-supplied spent record, asserted signature,
amount, purported proof/receipt, PMT or externally supplied fee. Require
exact selected record and canonical committed element bytes, and bind
root/point to this same source header.

This immutable fixture profile must use **200 maturity, 10000 storage
parameter, ghostdag K=20 and byte/script mass factors 1/10**, not the
current native TN10 parameters. The module invokes the existing transaction
isolation, profile-independent relative-sequence rule, actual existing
storage mass calculation, and canonical signature-context digest/verifier.
Archive-only maturity and value checks are bounded and independently
compared against the pinned Rust methods. Output total, fee, mass and
digest are derived from exact consumed/created values and verified original
public witness. No new signatures, no secret material. Unsupported input
forms, v1/covenant/unknown scripts, nonzero absolute lock, missing source
or unsupported state fail closed. The returned receipt always denies
current history and current accepted-past authentication and live admission.
No writer.

### Actual original archive evidence

- Consumed outpoint:
  `937fbaaf3b71ac8ef8c9496b06c5a3ed3abc9d5c768312fe761356154791189a:0`
- Actual non-coinbase record accepted DAA597, containing DAA601, sequence0.
- Input 21,484,374 sompi; outputs 10,742,187 and 10,742,186 sompi; fee1.
- Storage mass0; compute2036; transient1264.
- Transaction ID: `8beb1dc19819fb7bbf8a45c491a50c11b0d5bd62eed5863ffb44dd7f9a462a1d`
- Full hash: `960fecab6dce176dc5e0c76538650e9bb1b189a7bdbf12c779eb3f7e48c06bda`
- Exact original signature digest:
  `a8e903373dba5d453b2b213bffa66a95d84241117bde2f51aa67150c3e6bb432`

The fixture is not live mainnet/TN10, and its historical proof disables
PoW. This successful native fixture path demonstrates concrete composition
of proof-content selection and scoped real transaction verification with
appropriate parameters; it does not establish network consensus or
authenticate general historical history. Future actual TN10 acceptance
must originate in independently validated state/history, never this
archive profile.

## Verification

    python3 -B verify.py --upstream /local/pinned-rust-source --native

Use local Blood0.0.22, Rust1.95.0, Clang for native. Independent Python
canonical header/body/digest reconstruction from original SHA-pinned
archive, actual original point602 reconstructed row wire pin, prior
public BIP340 verification-only independent affine oracle, and actual
compiled pinned Rust maturity/sequence/input-amount/output-value methods
through typed one-input harness. The harness explicitly distinguishes
original values from boundary variants; no altered context carries the
original signature or gets a forged verification. Rust source
`consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`
SHA256 `8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786`,
constants SHA256 `e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e`.
253 exact original-and-boundary inputs across three reference outcome
categories. All reference variants retain nonnegative signed-DAA domain
and positive isolated output values; no Rust-overflow behavior claimed.
Both engines check genuine current TN10 public body 48 unresolved input
occurrences and reject archive cross-profile/altered/incomplete context.
Native additionally executes entire original 987-row MuHash and original
public signature; VM tests the bounded refusal and rule cases rather than
claiming the complete old archive cryptographic proof in that backend.
Source-only staging, no peer contacts, state mutation, or signing.
