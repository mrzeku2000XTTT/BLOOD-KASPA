# Covenant-preserving lane body admission guard

Blood-native source-only extension for pinned Rusty Kaspa v2.3.0
([2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04)).
The earlier `txlab`/body canonical parser stored only a Boolean covenant
marker and rejected every present binding before block mass/lane checks.
Consequently valid KIP21 lane transactions with covenants could never reach
body isolation. This stage retains the exact original typed fields before
applying the existing body admission guards, with no change to previous code.

## Exact conversion and body/resource accounting

* `parse_full_typed` extends the original bounded canonical hash-preimage
  reader to preserve full v1 covenant marker 0/1, authorizing input u16,
  covenant ID32, and the original v0 Sigops/v1 Budget commitment. Invalid
  markers, truncated binding, trailing bytes, noncanonical roundtrip, and
  existing bounds refuse. This is hash-preimage parsing, **not** peer or RPC
  wire decoding.
* Prior verified typed encoder/transaction identity functions are copied
  verbatim into a minimal stage package; real v0 ID and v1 BLAKE3
  payload/rest/ID computations and BLAKE2b full hash. Every accepted raw
  body roundtrips exactly, its full Merkle root is computed and compared,
  and typed identities are bound to the same canonical bytes. Covenant ID
  and authorizing-input changes alter both v1 ID and full hash; mass/budget
  alone alter full hash, not v1 ID.
* Prior mass/lane body guard (same exact source functions, changed input
  conversion only): coinbase first/in isolation, noncontextual compute/
  transient mass and committed storage sum, original order compute then
  transient then storage before lane count and gas. Each noncoinbase
  subnetwork including native counts as a lane; coinbase excluded. Same
  user-lane gas accumulates saturating at u64 max; exact inclusive caps,
  original lane count-before-gas ordering. Root, identity, duplicate,
  double-spend, same-block chained outpoint guards preserved. Covenant
  output size adds exactly 34 bytes compute-size proxy and 136 transient
  units, v1 compute budget unit adds 100 compute grams. Fixed body
  1/10 byte/script factors are inherited; custom bounds are diagnostic.
* `inspect_body` exposes sealed body-isolation review, exact typed
  transactions, ordered lane gas totals, and explicit
  accepted_past_authenticated=false/current_authority=false. The caller's
  expected Merkle root is not established as a current header or consensus
  tip by this package. `review_body_lane` composes the prior v1 user-lane
  context and actual script VM only for a transaction copied from that
  body and caller-supplied UTXO/activation. A synthetic body with committed
  budget0 passes body isolation exactly, then supplied 135-byte UTXO script
  precharge fails 10000/9999. Budget1 adds 100 compute mass with unchanged
  v1 txid, body still passes, script succeeds at 10000/19999. This is the
  precise split between block resource commitment and later script
  execution; no actual UTXO authority is forged. Similarly authorizing
  input index1 for a one-input tx is preserved and structurally reviewed,
  but fails original contextual covenant authority check. No deprecated
  ZK verifier activation in this stage.

## Original reference checks

Independent Python 25 body cases include actual original public Custom450
row212 header/body (computed original root, genuine v0 ordinary signed body
ID/full hash retained, isolation totals compute2036/transient1264/storage0).
Other controls are explicit synthetic public covenant-bearing v1/lane bodies,
same-lane gas limits, native occupancy, saturation, mass rejection ordering,
duplicate/chained/double-spend priority, malformed marker/binding and stale
Merkle root, and body-vs-runtime budget gates. Previous independent BLAKE3
fixture oracle is pinned. No new signatures.

Actual standalone original Rust 1.85.1 compiles exact
`check_block_mass`, original `calc_non_contextual_masses` and estimated
serialized-size functions, ComputeCommit accessors, original transaction
writer/full/rest/input/output/outpoint const methods and HasherExtensions.
The original PreimageHasher is used; only the small typed transaction
containers and equivalent encoding flag bits are adapted. 18 exact
mass/lane gate outputs and 17 unique original full/rest encoder byte
comparisons pass (35 total). Hash verification in Blood and independent
Python, not a full Rust node or live network. Blood VM4/4 and native
Clang/LLD19 release4/4 (four grouped tests, all 25 cases); check passes,
lint one nonblocking value-copy advice; 4/4 external private aggregate/
sealed body bypass attempts refused by the compiler.

## Reproduction and limitations

Fetch exact public original corpus and reference sources from repo root:
`python3 blood-port/cli-replay/fetch_public_corpus.py`. Use Blood 0.0.22
and verified local Clang/LLD19; run
`bash blood-port/covenant-lane-body-guard/test.sh`. Optional
`RERUN_RUST=1` with RUSTC set to rustc 1.85.1 reruns the exact reference.
The stage reuses all SHA-pinned previous user-lane sources (no full replay),
previous exact typed identity and prior raw cursor/body guard source.
Native stage 62 files pinned; source-only receipts, no binary/private data.
Scope remains bounded to the existing canonical reader limits, no general
current-node admission, accepted-past authentication, full UTXO state,
current receipt, peer transport, real funds, signature generation, mining
or external publication.
