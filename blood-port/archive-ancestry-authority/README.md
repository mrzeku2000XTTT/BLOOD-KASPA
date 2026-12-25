# Archived canonical ancestry authority and sampled context derivation

Blood 0.0.22; pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. New standalone Blood-native,
offline, capability-free **archive context** API. This is not proof
validation, full contextual header acceptance, or network import. It
requires an independently authenticated expected archive commitment, but
no caller-supplied graph edges, merge membership, blue-work witness,
DAA-score witness, or cached-window members.

## Commitment and API

`kaspa.archive_authority.open_archive(profile, input: Vec<HeaderInput>,
expected: [u8]) -> Result<VerifiedArchive,Error>`, with private verified
state. `HeaderInput` is a 32-byte expected public ID and its complete
canonical hash preimage (not wire data). `snapshot_pin` defines a
versioned, domain-separated **KBARCH01** SHA-256 commitment over one-byte
profile discriminator (CustomPruning=1, GoReference=2), LE64 row count,
then for each input row its hash32, LE64 preimage length and actual
preimage bytes. Exact order, every header field and profile are committed.
A digest is **not** a signature or issuer authentication; an expected pin
supplied by the candidate itself does not establish trust. A genuinely
authenticated source must deliver the expected digest out of band; these
tests pin the actual public archive bytes using an independent Python
oracle. The API does not connect to an authority or store any keys.

- Require every original canonical header parse and independently
  recompute keyed BLAKE2b-256 BlockHash from bytes. Require the exact
  known Devnet genesis identity at row zero and complete chronological
  parent history thereafter. No trusted summaries or pruned checkpoint
  shortcuts in this API.
- Verify all direct parents known earlier, nonduplicate and mutually
  incomparable; bit-packed inclusive past closure. Higher-level listed
  parents must also be known strict DAG ancestors, and mutually
  incomparable within each supplied level. Verify the header's actual
  pruningPoint reference is a known strict DAG ancestor, excluding the
  genesis special case. These are structural checks; they do **not**
  determine missing levels or check exact proof-derived parent levels or
  the pruning-point scheduling rule.
- Reuse the unchanged verified 512-row scalable GHOSTDAG implementation.
  Derive every per-block work from canonical compact bits, selected parent
  by work/hash and complete ordered blue/red mergesets. Require exact
  original blue score and 24-byte cumulative work. No witness from a
  caller supplies those values.
- Reconstruct both DAA and PMT sampled caches from the original graph.
  For each row: selected parent first; other blue **and red** merge
  members together in descending (work, raw hash); ignore genesis on the
  direct-genesis edge and classify members below the current blue-score
  threshold (`max(0, score - difficulty_cap*2)`) as non-DAA. Derive
  DAA score as selected-parent DAA plus eligible count and compare the
  actual header. Samples at every 2 / 10 eligible DAA increments
  respectively. Inherit the locally derived selected-parent window,
  push current samples, retain the highest work/hash bounded set;
  canonical descending list representation of the upstream bounded heap.
  All returned cache members must lie in the strict DAG past.
- `context_at` returns a copy; `context_for` checks exact known identity
  **and** canonical preimage, then returns the full derived context,
  including direct parents, ordered colors, ordered mergeset, non-DAA and
  eligible members, current samples, current and parent's two cache lists,
  and own record fields. All members are stable snapshot row IDs; select
  `context_at` for the corresponding record. No caller mutation changes
  the stored authority. Genesis uses row_count as selected-parent sentinel.
- `verify_claim` matches a proposed header/proof context against exact
  derived ordered member/cache lists. `is_dag_ancestor` and
  `is_selected_ancestor` separately distinguish inclusive ancestry
  relations. `bind_anchor` looks up the two canonical headers and requires
  selected-chain ancestry, returning authentic pinned record metadata
  rather than caller-attested relay work. `bind_pruning_reference`
  additionally derives the anchor from the containing canonical header's
  actual pruningPoint and requires both selected-chain links. These are
  conservative archive binding checks, not MLS comparison or complete
  proof validation; all anchor receipts return adoption_allowed=false.

## Supported profiles and bounds

Both profiles are the **public test archive overrides**, not default
Devnet/mainnet/TN10. They explicitly set 1 BPS, activation at zero,
skip_proof_of_work=true, difficulty sample rate2, median sample rate10,
max parents81, max block level254. Custom pruning has K20, difficulty
cap32/min16, merge limit64; standard Go-reference K124, difficulty
cap661/min150, merge limit1240. PMT cache cap27 in both. Profile enum and
commitment isolate the configurations. Scope bound 512 total headers,
16,384 canonical preimage bytes per header and 2 MiB aggregate before
digest; original parser also bounds level counts to255. Each listed
level must be nonempty/≤81 in non-genesis. Complete direct graph is
rooted at canonical genesis; no missing/forward/self parent. Finite
cache/bitset storage; exact checked Uint192 work and DAA increments.
No cropped archive, network activation selection, external historical
authority signature, nonce search, PoW acceptance, DAA **target**
calculation, PMT **timestamp** validation, precise higher-level proof
checking, UTXO, transaction body/script validation, storage durability,
pruning candidate acceptance or independent node functionality. A
successful open authenticates a corpus against its expected pin and
validates only documented derivations; a caller may not interpret it as
live consensus acceptance. Ordinary transaction bodies in the source
archives are not decoded or validated here.

## Independent archive evidence

Independent Python reads the pinned gzip archive, serializes original
canonical headers, recomputes BlockHash and compact work, and verifies
GHOSTDAG with ancestry sets and explicit re-counted blue anticone sizes.
It reconstructs each sample stream by walking the entire selected chain
from that row to genesis rather than reusing incrementally cached lists.
Once the stream is independently rebuilt, retain the greatest work/hash
members. Tests compare SHA-256 over exact canonical row-context digests
(all record fields, lists, ordering, both current/parent caches) and over
every inclusive direct-DAG ancestor pair. Expected receipt digests are
generated from the original archive + independent oracle, never from
Blood's output. The exact per-row oracle members/source hashes and
archive config are in `source-receipt.json`.

| Actual archive | Headers incl. genesis | Final blue/DAA scores | Final DAA/PMT cache sizes | Evictions DAA/PMT |
|---|---:|---:|---:|---:|
| Custom pruning depth | 221 | 216/215 | 32/21 | 231/0 |
| Goref 1060 transactions | 266 | 264/263 | 131/26 | 0/0 |
| Goref no-transactions prefix | 512 | 508/507 | 253/27 | 0/68 |

**999 actual header occurrences**, 381,741 exact ancestry pairs and
103,155 current-cache member occurrences across these full native
snapshots. Original files are separately pinned, with exact expected
snapshot commitments:
- custom `bbc2fd157c7783ab9486514d7f2ea56c03a9917a6dadd94bed238a912e0d3df5`;
- goref-1060 `238c3785fa44776290dab649eea8c7530164e74142edd5a59735dd7df5f08b2e`;
- goref-5000 prefix `97ab24ab3b6e23451ed50426301d96bb23d174bc00d9a02d362b4df34c0dcc20`.

All original observed colorings are blue, and original non-DAA
members are the genesis exception. Independent **synthetic**, canonical
Devnet-genesis-rooted structural fixtures add a 25-row broad fork with two
red members (DAA score > blue score), plus a 74-row stale-score merge
where a red member is independently excluded from the DAA sampling
index. Fixed synthetic nonces are solely structural fixture values; no
mining, signing or PoW claim.

Negative tests: independent re-sealed canonical incorrect declared
blue score/work, DAA score, missing direct/indirect parent, known but
unrelated indirect parent, duplicate or ancestry-related parent pair,
and unrelated pruning reference. Old commitment rejects mutation,
reordering, truncation and profile switch; freshly sealed malformed
identity/genesis/duplicates/forward edges rejected. Actual original
row10 claim succeeds only with selected parent7, merge [7,6], parent cache
[5,4] and current [7,5,4]. Omitted merge/cache, unrelated sibling
sample, wrong order/wrong selected parent, fake median sample or raw
preimage identity fail. Row6 is a real DAG ancestor but **not** a
selected-chain ancestor of row10 and cannot authorize an anchor relay.
A real containing row7 pruning reference binds exact genesis and relay10,
but not an off-chain containing row6. Unknown proof headers and oversized
inputs are refused.

## Reproduction

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

The test runner stages a source-only copy, with explicit VM/native scale
lanes. VM tests actual original 25/15/15-row prefixes, synthetic red fork,
and all false-context/boundary negatives. Native also tests actual full
221/266/512-row archives and 74-row stale threshold fixture. Larger
cases are explicitly native-only; no claim of VM monolithic performance.
Blood compiler 0.0.22, native verified Clang 19.1.7 x86-64, no network or
funds in either engine. Reused files in this new package are byte-identical
to earlier modules, including scalable GHOSTDAG SHA-256
`03a4dfd390c1cf70ed0ed1c28931efa3b93f6bb1506bfac7fccfcfb872ee99a5`.

Pinned primary sources:
[GHOSTDAG protocol](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs),
[ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/ordering.rs),
[sampled window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs),
[difficulty eligibility](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[ordered merge lists](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs).
Exact fixture/source SHA-256 and copy receipts recorded independently.

Final verification: **19/19 VM, 23/23 native**, no failures, skips or
refusals; both check and lint zero. Independent regeneration --check and
five byte-identical reused source checks passed. See verification.log.

## Cross-package authority privacy hardening

Explicit `priv` on all `VerifiedArchive` stored fields and `priv fn` on raw
`on_chain` helper. Before hardening an independently declared consumer package
compiled a forged all-empty `VerifiedArchive` literal because bare Blood fields
are not private. After hardening, three distinct compiler-negative cases
(refused foreign literal, same-namespace impersonation, direct raw chain
helper) pass in each byte-identical copy. Same validated public constructors
and readonly lookup APIs; no profile or algorithm change. Current authority
source SHA256 `5bdb5604754d4f91bb61eb7b1ce5b44464a1654e34fcd307464b981bb59396f5`.
Full previous VM/native suites revalidated, zero lint findings; see
`../archive-pruning-finality-authority/prior_privacy_audit.py`.
