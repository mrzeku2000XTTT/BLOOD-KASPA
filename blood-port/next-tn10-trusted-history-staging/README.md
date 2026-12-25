# Trusted-history ordered local staging journal (stable TN10 path groundwork)

New bounded **content-only** staging/restart adapter, pinned Rusty Kaspa
v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`. It is intended for
proof/trusted-history evidence admission after a genuine validated source
manifest exists. It does not adopt a current pruning point, authorize a
current proof, call the existing externally asserted authorization gate,
or mutate any actual consensus store. No public network, keys, mining,
funds, signing or real disk write.

The actual upstream `sync_and_validate_pruning_proof` receives ordered
pruning points (first genesis, last proof point), trusted metadata chunks
then end, a full pruning-point block first, full anticone entries before
header-only chain entries, then Done. Only after validated
proof/metadata/finality/current-history staging can upstream start
post-proof state progression. The actual `TrustedDataPackage::build_trusted_subdag`
and `apply_proof` perform more graph/metadata/finality work than merely
decoding an entry. This package reuses the existing canonical envelope,
trusted metadata/header and full-block Merkle-root decoders, **does not**
implement their transport/session or manufacture previously absent
independent proof authority. Scope: v11, max 96 total messages (below
99-entry continuation window), <=16 batches of <=16 messages, <=60,000
bytes marker, <=2 MiB WAL. This is not a production network cap.

## New behavior

- Manifest pin `KBTHMNF1` binds externally expected source and generation,
  exact genesis/point/UTXO/accepted-sequence roots, SHA-256 of every
  ordered received frame, and batch boundaries. Its expected pin comes
  from a verified exact local manifest; a pin merely supplied by a caller
  cannot authenticate network authority. For the original archived
  regression the source is the fixed gzip hash and generation the
  independently recomputed full 1,200-header source pin (not an active
  Testnet 10 generation).
- `begin` returns an opaque typed immutable stage; no authority flags
  are caller inputs. Decode every actual nested frame through the prior
  known parser. Check history's exact endpoints and point UTXO and
  accepted-sequence commitments against its canonical header. Meta
  chunks must exist, metadata identifiers are unique, metadata end
  explicit. First full entry must match the complete point header from
  history, each full entry must have exact matching canonical metadata
  header; entry decoder checks actual transaction Merkle root. No duplicate
  entries, full after header-only tail, bad phase, or early/missing Done.
  Deeper DAA/anticone/selected-parent/trusted-body acceptance authority is
  a distinct gate (not solved here).
- `append` independently checks expected staging generation, exact
  ordinal, batch size and each raw frame digest. It computes a rolling
  `KBTHT001`/`KBTHTF01` transcript commitment over manifest and exact frame
  digests. Full typed stage and accumulated byte projection are updated on
  an immutable copy; only one actual prior `kaspa.journal.encode_frame`
  atomic removal/add replacement of the opaque marker occurs for the
  batch. A refused batch returns no new Stage; the previous Stage remains
  unchanged. `KBTHGEN1` binds manifest and revision plus image and WAL
  hashes.
- This is a distinct isolated journal marker `KBTHJ001` at existing
  codec-supported opaque metadata key `1c01`, **not** actual Rust
  RocksDB header/ghostdag/reachability state and not a valid production
  virtual-state marker. Value contains manifest, phase, transcript, exact
  ordered frame count and each framed raw message. No other store data
  is written. No journal parser/format replacement.
- `finish` requires exact complete ordered manifest + explicit final
  Done and checks full existing WAL replay. `reopen` takes only the
  separately pinned manifest, immutable checkpoint and WAL; no in-memory
  prior Plan/authority assertion. It checks actual journal integrity,
  complete terminal marker, replays every stored exact raw message
  through the same canonical parser and stage rules using the original
  batch boundaries, reconstructs canonical image and entire WAL and
  compares exact bytes. Truncation/corruption/foreign generation and
  incoherent marker are refusals, never state admission. Returned
  `LocalPlan` has private fields; `adoption_allowed` always false.

## Exact original archived source and reproducible scope

The original public Custom450 Go Devnet history is explicitly skip-PoW,
not TN10. Its original point206 and the complete 68-header selected
threshold chain (point206, selected203, remaining 66 headers down to
genesis) are preserved. The original archived root and sequence are
carried unmodified and actual body contains its original transactions.
The independent verifier:
- checks the exact gzip source hash, all 1,200 canonical BlockHash IDs and
  original ordered source pin, exact original prior point206 history and
  threshold-chain identities, every first-parent maximum-work selected
  link, and unchanged original archived body bytes from the prior pinned
  body replay receipt;
- uses official pinned protobuf schema/protoc for every original header;
  reconstructs V11 history message, two original selected/merge/score/work
  metadata projections, metadata end, original point206 full body, original
  header-only selected-chain tail, Done. The source's original archive
  does not record complete trusted-wire GHOSTDAG anticone-size maps; they
  are deliberately omitted. This is a **reconstructed local projection**,
  not a captured peer transfer, not a complete original trusted anticone
  stream, and no claim of full metadata validity or MLS authority.
  In particular the selected203 header is supplied in metadata; its
  header-only tail is the remaining 66 records, as independently pinned.
- computes expected manifest, transcript commitment, exact final encoded
  journal image incl CRC independently in Python.
- VM uses an explicitly shortened actual original projection (two tail
  records, no true complete history claim). Native also exercises its
  full 66-row tail projection with 71 outer frames and six immutable
  atomic batches. No truncated projection is accepted for the full
  manifest. Re-pinned wrong order, full/duplicate entry, wrong roots,
  stale generation, incomplete seal, corrupt or torn WAL refuse.
  External compiler test rejects construction of private LocalPlan.
  No new full Rust executable or genuine non-genesis peer proof test
  is claimed.

Reproduce with verified local Blood 0.0.22 and pinned source trees:

    python3 verify.py --source /hydrated/original/rusty-kaspa \
      --upstream /exact/stable-v2.3.0

The upstream root supplies the unchanged official files/schemas and the
hydrated source root supplies the independently pinned original archive
and previous original acceptance fixtures. See `VERIFICATION.txt`.
This package is a separate reviewed stage for a future native runtime
adapter; no combined node executable release is claimed by these tests.
