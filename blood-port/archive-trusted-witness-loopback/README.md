# Original archival trusted-pruning data wire witness

Independent native Blood producer/consumer for the actual Kaspa
`/protowire.P2P/MessageStream` trusted pruning point history, metadata,
full point/anticone and header-only selected-chain tail. Dedicated
**original Custom450 Devnet skip-PoW archive laboratory only**, not
a real TN10/mainnet node, unmodified Rust peer, historical peer packet
capture, ordinary live pruning proof adoption, accepted-state DB, or a
replacement source for unavailable current history. Literal local
127.0.0.1 inside fresh isolated PID/network namespace, dedicated
non-network handshake identity and no addresses/discovery,
private wallet, signing, funds, mining, public network, or publication.

## Authentic underlying archive and native authority

Rusty Kaspa v2.3.0 exact pinned commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, original public Custom450
integration archive
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Open the previously independently authenticated canonical 3,056-row
source (SHA256 `27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2`)
and reconstruct separately in each native role:

- Exact original archival point206 and first-reference relay657, using
  previous sealed native compact pruning proof descriptor builder.
  255 levels, 471 references, 175 unique, descriptor pin
  `87319e6b7c30e6733d52779d64950dee1f661839316074ea2a935584d012ed06`.
  This is a complete-known-retained archive descriptor (skip-PoW),
  not a live pruned-store proof nor captured proof wire.
- Native exact historical cover over actual 658 original rows, retained
  GHOSTDAG raw pre-prune sparse anticone metadata, sampled DAA window
  cover and ancestor relationships. Native sealed cover pin
  `19fd25b3dd5c848defc00f9e409f1a547da62ca22ea0ad0d47e6d50860fff75a`,
  metadata pin `d560f099a51d2ce2b328f8eb004ad649244d09c978db3ea6f5ef924fe39bd3c3`.
  7 original full point/anticone rows [206,204,205,207,208,210,209],
  77 raw metadata rows, 28 legacy standalone metadata rows, 43 separate
  header-only chain tail entries, none treated as full body.
  Explicit single-parent archived relay perspective, not recovered original
  virtual state.
- Exact original proof history [0,206] and canonical identities, original
  transaction IDs/full hashes and transaction-hash Merkle root of all seven
  full trusted entries. No deprecated per-block DAA or GHOSTDAG indices
  sent, matching the pinned Rust implementation. Private fields on
  sealed Prepared/Review; no current-import capability or caller
  attestation accepted. A correct archived wire is not state authority.
- The known original tiny DAA-window profile has 91 missing PMT sample
  occurrences (13 unique; 11 absent even after header-only tail) in the
  preexisting retained metadata cover. This scope explicitly does not
  claim complete PMT reconstruction or consensus-state application, and
  cannot promote any current authority.

The pinned previous independent Python oracle rebuilds all raw metadata
from original archive, including source-derived sparse anticone counts.
`generate.py` reconstructs exact official protobuf frames using pinned
schema/protoc, cross-checks original transaction preimages/hashes, and
emits separate input artifacts. Both producer and consumer receive only
original canonical header source and exact digest/size/frame-index plan;
only producer receives original reconstructed wire frames. Consumer has
no complete metadata wire or complete trusted body bytes compiled or
provided as input; true positive receives them from the native socket.
No independently expected raw response is used as substitute for one
received. Generated binary/include scratch is not shipped.

## Protocol ordering

Pinned upstream reference
`protocol/flows/src/v10/request_pruning_point_and_anticone.rs`,
`protocol/flows/src/ibd/trusted_data.rs`,
`protocol/flows/src/ibd/streams.rs`, 
`protocol/p2p/proto/{p2p,messages}.proto`,
`protocol/p2p/src/convert/model/trusted.rs`,
`consensus/src/processes/pruning_proof/mod.rs`.

- RequestPruningPointAndItsAnticone (40, blank route), PruningPoints (47,
  exact original two headers). V11 three nonempty TrustedDataChunk (66)
  with original reconstructed raw metadata order partition 32/32/13,
  followed by TrustedDataChunksEnd (67). Local lab deliberately smaller
  chunk budget; the official upstream threshold is 20MiB. V10 one legacy
  TrustedData (52) with the same 77 DAA rows and 28 actual legacy pairs
  reconstructed from known archive. Verify exact canonical raw metadata
  against previous opaque archival cover (v10 projects original shared
  field1 encoding into identical 3 chunk payloads and verifies every
  original standalone pair's complete normalized GHOSTDAG).
- Exactly 50 BlockWithTrustedDataV4 (51): 7 original complete canonical
  blocks, then 43 original header-only entries, strict source roster,
  identities, original full-hash Merkle root, zero indices; Done (37).
- Shared producer/consumer pacing at the exact upstream 99 entries:
  mandatory RequestNextPruningPointAndItsAnticoneBlocks (56) before next
  entry or Done, even at exact final multiple; wrong route or content,
  unexpected continuation or premature half-close refused. **This actual
  original point has only 50 entries.** The genuine transport must not
  artificially invent 99 rows to claim a positive continuation. Pure
  test exercises the exact 99/198 threshold and refuses 56 in all other
  phases. Actual isolated negative sends unsolicited 56 before request40.
- Pin the complete raw outer application frame by size/SHA256 and ordered
  type from independent protobuf generation, validate canonical source
  header/full-block content and raw metadata after actual recv, bounded
  2MiB cumulative/256KiB individual and 128 entries. Fail closed on
  wrong pins, metadata, route/order, unexpected completion, 120-second
  read/240-second accumulated metadata timeout. Separate review remains
  archived-only and `current_admission=false, pmt_complete=false`.

The native transport preserves official fixed 64 queued actions via
previous exact staged handler accessors and bounded continuation adapter:
at most 32 response sends per callback or continuation poll, no
increase of fixed runtime cap, no extra protocol acknowledgments,
no modifications to previous packages. Explicit loopback identity
separate from all official networks. Reproduce with verified Blood
0.0.22, pinned LLVM/Clang19, protoc; set own writable TMPDIR:

```sh
python generate.py
python verify.py --blood /verified/blood
python verify.py --blood /verified/blood --native \
  --receipt /private/trusted-receipt.json --capture /private/actual-wire.json
```

No authentic current ordinary proof, trusted state, PMT coverage,
full live consensus application, public-peer sync, or storage authority
claimed. The separately verified genuine official local TN10 genesis
reference refuses ordinary trusted-data at genesis; do not fill that
gap from this archive.

## Final measured results

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), LLVM/Clang19.
Independent strict clean staging: 46 exact source pins and 219 staged
file pins, all three packages type check and lint zero; VM3/3,
native release3/3, two deliberate external compiler privacy denials
(opaque review construction and reading sealed preparation field).

| Actual local protocol case | App frames | Full / header-only entries | Metadata | Result |
|---|---:|---:|---|---|
| v11 positive | 57 | 7 / 43 | 77 in 3 chunks + End | native exact archive metadata, header and body parity |
| v10 positive | 54 | 7 / 43 | 77 plus 28 legacy pairs | native exact raw metadata, headers and body parity |
| v11 early unsolicited 56 | 1 | 0 / 0 | none | Refused before request40; no review |
| v11 late unsolicited 56 | 58 | 7 / 43 (earlier completed archive witness only) | 77 | Refused after Done; client discards review, no additional entries |

Each scenario separately launches native producer/consumer inside actual
loopback-only PID/network isolation, matches the real Pong challenge and
every actual received producer request with the actual consumer send log,
independently decodes every observed frame with original protoc, and
checks source-derived frame length/hash. Respective bounded pending
continuations were [24], [21], [], [24], with fixed official runtime
queue unmodified. Actual positive v11 raw app traffic is in
`ACTUAL-TRUSTED.json` (SHA256
`fe4ac4bf13830d9a96e83c1158060e356246fa39f302d529fcd7097eb0a252bf`),
identical across two strict independent native runs. Final
`VERIFICATION.json` retains all four actual scenario outcomes, raw
wire evidence and source/isolated execution checks. Field66 inner
payloads 24,538 / 22,343 / 11,641 bytes, matching exact previous
independent metadata pin. No complete metadata/trusted entry payload
preloaded on consumer or compiled into either executable.
