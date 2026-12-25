# Atomic combined pruning-stage review: original archived point206

Native Blood **all-or-none local evidence recovery**, not a production
database commit, proof adoption, current node authority or public network
IBD. Compose the two existing independently tested journal packages
unchanged, under one exact common historical proof/source generation.
Stable reference v2.3.0 at 2607c4629fe3eddad4e957247c6955358fc96e04.

## Scope and provenance

No complete authenticated ordinary TN10 snapshot has been acquired. The
only positive composition is original Custom450 Devnet **skip-PoW**
point206 archived fixture (source gzip SHA-256
b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970).
The actual previous archive-startup validator observed its canonical
fixed header fails no-skip PoW. Its exact independently reconstructed
28,125-byte KBPRST01 artifact has checkpoint pin
85db23497918f7a744a3f39f1f8dcf5d27000126959e99a9da9caaa974d80acf.
The local tip320 full-window proof is a separate historical diagnostic,
not an ordinary peer proof or full-capacity window at point206.

open_archival accepts only this precisely fixed archived receipt:
independent exact length, whole SHA and footer hash, original source
identity, version, point/tip/sink, canonical header pin, originally
recorded fixed-PoW rejection flags. Extract the prior local window proof,
history endpoints, 68 selected IDs and all 198 original physical
pruning entries. The selected-roster digest KBAPSEL1 and common
generation KBAPGEN1 bind archive gzip, source roster, historical
checkpoint and local-window proof, genesis, point, root, sequence and
selected history. It cannot be replaced by a different archive profile,
ordinary proof or separately verified TN10 empty-genesis receipt.
This is a content identity, not consensus authority.

## Exact pair propagation and recovery

- Rebuild prior trusted-history and UTXO-snapshot staging manifests with
  precisely that new common generation. Their earlier journal/manifest
  pins change; original header/frame/chunk/UTXO bytes remain unchanged.
  Trusted projection is original point body, two metadata projections,
  66 selected-tail headers and explicit Done: **not** a complete original
  trusted anticone/DAA cover or actual captured peer transfer.
- PairSpec requires both manifests, each checkpoint/WAL/image pin and
  exact prior UTXO artifact pin. prepare accepts only the two opaque,
  completed child plans. Their reports must bind identical generation,
  point, root and respective expected profile and sequence, raw/canonical
  point source header, exact manifest/base/WAL/image digests. Decode the
  existing trusted marker using unchanged frame parsers; recompute the
  selected IDs (point, supplied selected parent in metadata, exact
  original tail) and compare all 68 to the archived startup roster.
  No new selected-parent/GHOSTDAG/MLS validation asserted.
- Compare every original physical UTXO row/value against final snapshot
  (not only equal MuHash): exact 198 rows with original pruning-prefix11
  mapped onto the existing isolated review-only prefix27 mirror. Exact
  count permits only the existing expected marker in addition.
- After both child plans match, create third distinct local KBAPJR01
  marker bound to exact KBAPMAN1 pair pin, generation and both child
  artifact hashes. One existing atomic WAL replacement from pending to
  complete, replayed. References immutable child pairs; does not modify
  their journals or pretend actual filesystem multi-file transaction.
  This third isolated marker at opaque metadata key 1c01 is not valid
  active-pruning/virtual-reachability state.
- reopen receives separately pinned pair manifest, exact original
  historical receipt, child manifests/bytes, independently pinned two
  original UTXO chunks and combined checkpoint/WAL. Missing, truncated
  or swapped child bytes fail. Reopen trusted-history WAL from separate
  manifest; regenerate complete UTXO snapshot from original chunks and
  compare its exact checkpoint/WAL via existing replay. Re-prepare both
  against original archival binding. Third journal must have one complete
  replayed marker; compare canonical checkpoint/WAL and resulting image.
  No partial success or result for only one child. LocalPair private;
  adoption_allowed always false. Existing child decoder/journal bounds
  remain; local callers must bound file reads before passing byte arrays.

## Reproduction and actual receipt

    python3 verify.py --source /hydrated/original/rusty-kaspa \
      --upstream /exact/stable-v2.3.0

Two exact prior independent original fixture generators, pinned startup
source, prior original header/body/UTXO verification, and independent
Python projection/CRC/physical WAL encoder. No Blood-generated outputs
used to derive reference child/third journal hashes. No newly executed
full Rust ordinary-peer consensus proof; historical reference data is
not proof of independent TN10 sync.

Verified Blood VM: complete historical proof decode, common manifest and
selected binding, mismatch refusal. Native also runs immutable child
staging (71 reconstructed trusted frames in six batches, 198 exact
snapshot rows in two chunks plus Done), exact third journal preparation
and full all-or-none restart.

Independent combined image:
133c1aca38eb1eae2eb12023ec69aaf526add7f1799c0290a1a16e644b4c5925
Combined WAL:
350327f2d8c44d73cb60d18ba3588bd1be5c7bc20817f4421915bca67903a5bc
Pair pin:
07bab72fcc6b40e550b4023947776d99161052828050d335e7fc946b98ccc73a

A second actual sealed trusted child with **same content, root,
generation and frame count, but different valid batch partition** is
refused against the exact pinned pair. Each truncated child and torn
combined WAL refuses. Compiler rejects external LocalPair construction.
See VERIFICATION.txt. No public peers, live state writes, signing, funds,
mining, current consensus authority or mainnet.
