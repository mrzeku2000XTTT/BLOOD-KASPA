# Disposable durable archival pair recovery

A native, actual filesystem materializer for the previous exact archive-
only combined journal. Stable Rusty Kaspa reference v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04. It does **not** create/write a
real Kaspa node directory, request network history or authorize current
state transition. Positive scope is the prior fixed original Custom450
Devnet skip-PoW point206 fixture: original historical checkpoint
85db23497918f7a744a3f39f1f8dcf5d27000126959e99a9da9caaa974d80acf,
68 selected-chain IDs, bounded 71 reconstructed trusted frames (not
complete anticone/DAA authority), 198 original UTXO rows; identical prior
independently calculated generation and combined pair.

## Actual durability, isolated files only

The previous package proves the deterministic pair bytes in memory
without filesystem actions. This adapter does not change it. Path
construction restricted to disposable Linux directories with prefix
/tmp/blood-archive-pair- and 8..64 alphanumeric/underscore/hyphen suffix,
not arbitrary paths or node directories. Driver makes a new private
mode-0700 directory, removes completely after tests. As in existing
journal/persist disk APIs, caller must own fresh private directory with
stable unsymlinked ancestors and serialized single writer. No claim
about adversarial concurrent pathname races or production FS security.

- begin consumes the exact opaque prior LocalPair plus corresponding
  private trusted and UTXO LocalPlans and original Historical receipt;
  rechecks exact generation/pair/child byte hashes and refuses any
  existing-name overwrite before creating a new pair. Six immutable
  diagnostic files (two child checkpoint/WAL byte pairs, and independent
  expected combined witness checkpoint/WAL) use actual stable durable
  writes and exact bounded no-follow readback. The separate actual
  mutable diagnostic checkpoint/WAL use existing journal.create_pair
  and contain **only initial pending marker and WAL anchor**.
  A prewritten immutable witness is not a successful durable commit.
  Partial setup refuses; do not retry blindly or delete/repair.
- commit reopens actual immutable child journals using existing native
  journal.recover, checks exact prior byte/image pins, compares immutable
  combined witness and exact pending active checkpoint/WAL anchor,
  invokes real journal.append_commit at revision0 for exactly existing
  sealed marker batch (previous sector-bounded stable append).
  Compare bytes to exact previously verified pair image/WAL and recover
  actual local pair. No authority status.
- reopen needs no original in-memory LocalPair/Pending. It reads bounded
  no-follow files, reopens both actual child journals and actual combined
  diagnostic journal, verifies immutable witness and active outer state,
  calls prior combined all-or-none recovery with independent manifests,
  original historical receipt and exact original UTXO chunks. Only
  three exact active outer states supported: complete WAL before
  checkpoint; published checkpoint with old WAL; published checkpoint
  with rotated exact anchor. Pending/incomplete/torn/corrupt/foreign
  generation refuse read-only. Returned Recovered private and cannot
  issue current adoption.
- Immutable expected witness preserves strict original WAL proof after
  actual local checkpoint rotation; actual completed mutable diagnostic
  journal MUST independently validate. Eight names remain distinct.
  This is not a cross-file real consensus transaction, actual pruning
  stability flag, peer import, or production virtual-state adoption.

## Measured verification

    python3 verify.py --source /hydrated/original/rusty-kaspa \
      --upstream /exact/stable-v2.3.0

Exact prior independent archive fixture generators and independent
Python child/combined physical WAL pins, no new full Rust executable or
ordinary non-genesis peer proof claim. VM pure path guard 1/1, native
3/3 (pure guard, actual native host filesystem test, simulated actual
outer-marker WAL cut sweep), check/lint clean, external private
Recovered construction refused.

Native host test creates eight transient regular files in fresh private
directory, refuses pending setup despite completed immutable witness,
actually appends exact combined WAL before checkpoint and reopens the
pair from disk with new historical source handle. Wrong generation
refused. Truncate final physical WAL byte, inject actual complete valid
foreign-generation trusted child (old separate source generation),
corrupt UTXO child WAL; require refusals without changing injected bytes.
Test-only restore original files, then simulate interruption after
checkpoint write before WAL rotation with actual persist.commit. Existing
disk recovery confirms that exact intermediate image and old WAL.
Actual journal.checkpoint rotates; cold combined reopen rederives entire
pair, verifies independently pinned final image.

Separate native std.sim.CutSweepTarget uses previous journal's exact
crash harness pattern with actual independently pinned outer-marker
bytes (no repeated consensus build per fault edge). All simulated
cut states recover either exact pending base or exact completed outer
marker. No physical-power-failure claim or production database testing.

Measured actual final transient file hashes include history WAL 651,340
bytes, UTXO WAL 143,210 bytes, original combined WAL 2,000 bytes
350327f2d8c44d73cb60d18ba3588bd1be5c7bc20817f4421915bca67903a5bc,
rotated 24-byte active WAL
42c74ec359aee0560f05948f62fbcb0f3c221d3b3d70cd973bcc96e3123a53d3,
and final 330-byte checkpoint
133c1aca38eb1eae2eb12023ec69aaf526add7f1799c0290a1a16e644b4c5925.
See VERIFICATION.txt for measured results and all eight transient file
hashes. No live network/mining, signing, funds, actual node state,
remote changes or mainnet.
