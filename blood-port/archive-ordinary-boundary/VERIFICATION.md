# Original archive ordinary boundary — verified integration

Pinned official Blood 0.0.22 (#22a8a91f), privately staged verified
Clang 19.1.7, source-only common offline workspace, disk-backed TMPDIR,
no verdict cache. Actual sibling source files staged unchanged,
byte-identical common header/transaction/Merkle/coinbase packages
deduplicated and only staging manifest names adjusted.

Independent `python generate.py --check` verifies original source gzip
SHA-256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`,
matching previous independent full archive context/prestate and actual
historical signature/diff roots, then independently computes full
child two-lane sequencing commitment directly from original source data
with Python public domain BLAKE3, exact KIP21 primitives, actual accepted
order, MSB compressed SMT and prior independently verified lane tip.
This Python oracle never calls native Blood outputs. Original source
row/header and later child metadata are unchanged, single custom
archive skip-PoW scope.

## Measured actual native boundary

| Actual phase | Full UTXO rows | Root |
|---|---:|---|
| Original row212 accepted-past, before own ordinary tx | 205 | `bb50eae8c724445d5dcbab5df505b986d47fbdec9b4339d4e8315dc547e9023a` |
| Child POV after selected source212's 5 coinbase outputs | 210 | `bcb22e56799f17891f956a848cf7f52a464c451e5c0107b587af6caeb2c3ec9f` |
| Original child row214 accepted-past after signed ordinary diff | 211 | `147704e523eb3aec34d20df7cb608d7a504bfd6b84287014f905732fa9e9caa8` |

Source row212 block ID
`e34f25e4ee6a8d6568e011b21d1add6c1c90ad708c93ea1fcda8ecf97d7dd7b2`,
child row214
`3de0bf98a736c52a10120570fad6a1b8e8404cebca4d2e6870277385542b425c`.
Real child selected parent212, complete blue/eligible merge order
[212,211], no red/non-DAA, DAA212, blue score213, compact bits504923419,
PMT1231006606918, independently checked source DAA210/blue211.
No invented context or source authority. Complete native prior prefix
and child proof functions return actual original computed proof digests;
both source / child fail their declared target as expected from explicit
immutable custom archive override (never valid PoW admission).

Actual accepted signed transaction ID
`457f02f71dd3e213297f52d816fba5415e0cda2303f5fbb205b3185cf192b69a`,
original full hash
`f6b75fb89fa615272ab968c6a8ec946698aa0f282a0728c18ffe8851a254b56e`,
original Schnorr signing digest (recomputed and signature verified)
`d5e21293c4d80e110eb45468884ace1028258d776abc2ef713579605e9329878`.
Source actual input coinbase accepting DAA6, 44,000,000,000 sompi,
outputs22,000,000,000 and21,999,999,999; original storage mass0,
compute2036/transient1264; accepted fee1 sompi. Own source validation
at source DAA210, acceptance rechecked at later DAA212. Output records
derive actual accepting DAA212. Native poststate exact root and full
typed state match independently rebuilt historical transaction adapter,
and original full immutable state/root restored by net-diff inverse
(remove1/add7 forward). No UTXO projection passed as input.

Child's own independently checked original ordinary ID
`2e4ab82fa10f0f40e6e02a12975a0566eab6181ee40d7ead196959c8358acdb1`,
original actual signing digest
`8703dbb0021e3a887c6a0e3bb6e551f7ecda6b3700d5ed10db19bd2a278bab2d`,
fee1. Verified against actual child state at DAA212, but **not applied**
to child's accepted-past state: output absent, spent row still present.
Native child current coinbase exact ordered payouts checked against
actual prior miner script bytes/versions and per-source fees:
44,000,000,001 to selected source212 (subsidy+1) and 44,000,000,000
to merged211 (subsidy+0), payload blue score213 and custom subsidy
44,000,000,000. No synthetic issuance.

## Exact KIP-21 first two-active-lane transition

| Field | Actual verified value |
|---|---|
| Child context hash | `564ca226d45734d65300eadce5900428e81bece058e16d3af8eacba560f7e7dc` |
| Existing coinbase lane new tip | `f8a554fe695eb4eb1f95f2a1085454b1dd9a32781907746ae3a02344aad283b8` |
| First native lane new tip | `743b1e5ed520a23a89b2169b131865ed7abf2abe9f9ba3912b79fee06efa0af9` |
| Active lanes compressed two-leaf root | `aa0f40571e4a0ca103c843ea3ad572aa31616737bd18f19edf1f7fa4a8358d86` |
| Inactivity shortcut row11 digest | `b7a1917a92bb3d859b5a9848df1690cbbee3bb8b0347554718be79e7636f2dd9` |
| Final actual header sequence commitment | `48819e63d44cb7ad38e367467fd3d30e8d389b1d28919d4eb77a8fc01e9d4c99` |

Both actual lane keys split at MSB bit3; full 256-level empty hash
semantics, actual collapsed leaves, branch and shared-prefix parents
implemented. New native lane parent reference is actual source212
sequence `dce41e94…8ac943e`, not an invented zero tip. Selected source
coinbase lane uses actual previously verified lane tip
`54b6a133…1ac1e8`. Miner leaves from exact source212 and sibling211
hash/work/payload in actual verified order, precise context and
inactivity shortcut. All 19 sequence constituent fields independently
checked against Python in VM and complete native replay. More than two
active lanes, arbitrary expiry and generic full SMT state persistence
remain outside scope.

Three VM tests: independent two-lane compressed SMT root and
same-key/zero-leaf refusal; complete new two-lane sequence calculation
from original source protobuf/IDs and independent verified child
context reference (diagnostic only, not positive VM 212-block replay),
wrong context refusal; wrong network, unsupported prefix, mutated
child original hash refusal without archive replay. The full 212-row
native production check (also tested release) combines prior actual
verified prefix and later header context, original source/wire/history
state and actual signatures, actual independently matched full root,
reversal, fee/reward and sequence commitment. Earlier modules already
verify standalone context/proof and transaction negative cases.
This is a bounded actual archival transition under explicit custom
skip-PoW, not production chain admission. No live network, key/fund
movement, signing, nonce alteration, actual node status or full
consensus claim.

## Final commands
- `python generate.py --check`: passed.
- `blood check`: passed.
- `blood test --engine vm -k "vm " --timeout 180`: **3/3 passed**.
- `blood test --engine native --dev --timeout 300`: **4/4 passed**.
- `blood test --engine native --release --timeout 300`: **4/4 passed**.
- `blood lint`: **0 findings**.
