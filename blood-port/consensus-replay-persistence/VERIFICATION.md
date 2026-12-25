# Actual verification results

Pinned Blood 0.0.22 official release (#22a8a91f) and privately staged
Clang 19.1.7, offline dependency workspace, disk-backed TMPDIR and
`BLOOD_NO_VERDICT_CACHE=1`. Existing dependencies untouched; the test
runner checks duplicate source identity before staging common dependencies
and adapts only temporary manifest paths/names.

Final run:
- `python generate.py --check`: passed. Upstream source corpus SHA-256
  `f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055`.
- `blood check`: passed.
- `blood test --engine vm -k "vm "`: **5/5 passed**.
- `blood test --engine native --dev --timeout 120`: **10/10 passed**.
- `blood test --engine native --release --timeout 120`: **10/10 passed**.
- `blood lint`: **0 findings**.

The initial selected VM run included two real, complete one-signature
chain-to-journal positive tests. Both refused at the compiler/runtime's
unchanged 67,108,864-byte work cap (four other tests passed, no assertion
failures). Both remain in the full native dev/release suite. The final VM
subset directly checks initial authority/staleness/full-root rejection,
malformed stored receipt and recomputed-digest totals corruption,
checkpoint metadata mismatch, missing later authority and a wrong
second actual linked transaction mass after first genuine signature,
plus independent exact multi-checkpoint receipt format and full root.
The VM subset does not prove physical durable host writes, complete
positive plan construction, or full two-signature combined replay within
the default cap. The earlier chain module separately verified each actual
signature in its VM path, and both actual signatures together in native.
No runtime caps raised or errors converted into success.

## Independent expected witness commitments

Actual published Go-reference transaction IDs:
- First: `34986fc977b74dc859c830e39decb0e8d7887eace20dc6d8981dc192bcab0bdf`
- Second: `36125430781b1c4399edb08f43482929278c8e25114e757c003908c4b193c7d4`

Original historical public Schnorr signatures are unchanged. Fixture roots
are computed by independent Python arithmetic and match the actual Blood
state at the three synthetic checkpoints:

| Index | MuHash root |
|---|---|
| 0 | `5ed0f9def527670e8f06c83e629cf34a70b3beb1f2c466180221a12c11c11b54` |
| 1 | `19ca221a8f9b696053c52ca6718da8f69ebd9d28b49387b96dd6ffc94bea6cca` |
| 2 | `109d7191f87b214adbe8ab850a10126180b542ec8166239afd5db579cee2e4f3` |

Exact independently generated marker encodings:
- First: 622 bytes, SHA-256
  `224b4f5b49b52c9db7089bb4870724861f9b0c5c010ebc87877735f0560ade11`.
- Second: 622 bytes, SHA-256
  `1acc51abafe11a596ebb6fd3dd01b08b9b049f2c43e80f71ba550a0716b57da2`.
- Whole linked chain: 934 bytes, SHA-256
  `dea546ff0c5809e630b572f38e7e36cbf38ab5c9a57582918cb3cc0629e669cf`,
  including the 818-byte complete latest raw chain receipt with actual
  digest `2f861069af218cb3e0cbaea82d7043af9bf25abe58523fcbef50415d665265c9`.

Native host positive tests perform actual TempDir durable create/append
and reopen, not mocked fs or expected row-count-only assertions. Two
linked signed subranges advance the local checkpoint top to 2 while
making a single WAL frame / durable revision 1. An incorrect claimed
final root on the second transaction returns the actual driver error
after first step, preserving both original disk files byte-for-byte;
incorrect initial root creates neither file. Exact successful retry
leaves the same WAL bytes. Real stable snapshot checkpoint then WAL
rollover leaves a header-only WAL, and inverse restores index 0/root0
at revision 2. The other host test does two successive independently
verified journal commits, reopens from retained middle witness, checks
the persisted second marker, rolls over, then inverts only the second
commit to restore first root/receipt at fresh revision 3. Stale retries
fail closed. The final host test regenerates a plan by validating
retained preimage and exact signed original request, injects an
incomplete final physical WAL byte, observes prior root and explicit
matching tail, refuses clean reopen/commit/checkpoint with no file
change, and independently classifies full after-image.

No live peer, signing, private keys, funds or current network validity.
Actual consensus admission, canonical Rust RocksDB files, complete source
block acceptance and KIP-21 commitment remain outside this package.
