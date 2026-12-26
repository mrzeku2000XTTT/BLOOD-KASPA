# Scope 7: recorded mixed sparse receipt, cold reopen, and isolated inverse

This additive laboratory checkpoint extends `archive-sparse-mixed-admission` and
its exact scope-7 typed UTXO/selected-chain journal. It is not a current Kaspa
node or synchronization result. The original Custom450 Devnet source is the
pinned public Rusty Kaspa v2.3.0 (commit 2607c462...) historical skip-PoW archive;
all network connections are private literal loopback, distinct native processes.
The state remains historical evidence only. No public peer, advertisement,
current admission, current state write, signing, mining, or funds.

## What changes

* The first native requester still durably records 61 actual observations,
  including eleven noncontiguous original body responses, and is killed with
  SIGKILL. The resumed native requester opens that exact independent pin, makes
  a fresh discovery/handshake, requalifies both original archive servers and
  receives the missing 97 original bodies. It records the actual 158 fresh
  application envelopes (48 qualification events, 13 requests, 97 responses);
  the immutable complete-receipt object and its checked pointer are committed
  before the original archive-state gate runs. Sender/recipient and independent
  protobuf bytes are checked by the isolated runtime harness.
* `KBDCRF01` binds the prior sparse pin, local original source, discovery
  endpoint metadata, fresh protocol/nonce and the two independently qualified
  role identity/nonces, bounded chronological direction/source/raw observations,
  source/body/route pins, and SHA-256. `KBDCRP01` is an exact 72-byte checked
  pointer. The old receipt is never rewritten. The codec has a four-MiB cap,
  maximum 256 observation records, and exact expected historical grammar.
* A second native executable has an explicitly smaller root capability set
  (Env/Fs/Stdio/Process), no grpc/http root dependency, no network entry or
  live receipt issuer, and no direct network service references in its root
  package. It accepts only externally pinned old/fresh receipt generations,
  original local source, original independent nonancestor row 319 and exact
  expected active joint generation. It reconstructs the canonical body set
  from recorded data and independently repeats the original archival replay
  before checking the physical state. It cannot construct `Acquired`,
  `SparseMixedEvidence` or an all-live source. `ColdMixedSource` is opaque;
  its private validator rechecks both graph qualification transcripts,
  deterministic per-peer route epoch and immutable body provenance.
* The same scope-7 identity is independently reproduced; no original
  scope-6 all-live or KBDVCOM1 storage authority is reused as its proof. The
  independent physical oracle reconstructs all three generations from actual
  archival typed source, including shard images and both selected-height/ID
  directions: row 211 (203 UTXOs, height 68) to row 320 (422 UTXOs, height 108)
  and back to exact original row 211 state (203 UTXOs, height 68).
* Rollback is exercised only on a separate isolated copy of the verified high
  journal. The native inverse staging entry prepares immutable successor
  objects but cannot publish the pointer. The harness kills it after the
  barrier and checks the old active pointer. A fresh no-redial process
  independently revalidates the source and commits the successor, after
  which exactly the active pointer changes. A final separate cold query
  checks the inverse and refuses the stale high generation. Originals
  (including both receipt objects and archive-parent servers' journals)
  remain byte-identical. The original high store is never rolled back.

The explicit authorization boundary is a local historical replay laboratory:
opaque source receipt != live acquisition != current consensus authority.
Recorded network provenance is verified during the actual test, while cold
replay checks pinned immutable content and typed historical validity; it does
not make claims about a peer currently being online or the stored bytes
constituting current authenticated state.

## Native CLI and rerun

Use the exact previous public source-only packages and pinned Blood 0.0.22
compiler/native LLVM toolchain, on Linux with user/network/PID namespace
support, Python 3 and pinned protocol schemas + protoc. No outside network is
needed. Run with a new private scratch directory (do not reuse original
production state or wallet data):

```sh
BLOOD=/absolute/path/to/pinned/blood ./test.sh /new/private/scratch/scope7-cold
```

The script stages two exact independent source manifests, compiles/runs VM and
native tests and compile-only external privacy tests, rebuilds all roles,
derives original public fixture inputs, checks remote response bytes absent
from the requester/cold-reader binaries, and runs native loopback tests
with only the isolated `lo` interface.

The separately built cold reader takes:

```text
cold-reader status|stage-inverse|inverse LOCAL OLD_PREFIX OLD_SHA
  FRESH_PREFIX FRESH_SHA LOCAL_COMPLEMENT JOINT_PREFIX EXPECTED_ACTIVE_SHA
  --archive-skip-pow-isolated-copy
```

Inverse staging waits on stdin at its checkpoint without publishing; closing
stdin also never publishes. The inverse action requires the exact expected
active high generation and fails closed on wrong source, prior/current pin,
missing/corrupt content, forged route, or bad owner-selected copy. It is not an
automatic repair/migration tool or permission to operate on live state.

## Published evidence

`SOURCE-SHA256.txt` pins the frozen scope-7 source-only dependency package;
`STAGED-SHA256.txt` and `COLD-STAGED-SHA256.txt` pin the deterministic staged
source graphs. `VERIFICATION.json` is the inspectable observed run summary and
independent physical verification outcome. It records a SHA-256 of the private
actual capture **without publishing that capture, compressed/reencoded bytes,
or receipt data containing raw observed frames**. The exact private capture
hash is a statement of what was retained locally; it cannot be independently
reverified from this checkout without rerunning the actual isolated native
exchange. No earlier raw withheld capture is required to reproduce this module;
the source and independent public archival fixture pipeline are sufficient.

Protocol/reference mapping (in the pinned original Rusty Kaspa source):
`protocol/p2p/proto/messages.proto`; `protocol/flows/src/v10/{address,ping,request_block_locator,request_ibd_chain_block_locator,request_headers,request_ibd_blocks,request_block_bodies}.rs`, `v10/blockrelay/handle_requests.rs` and `v11/mod.rs` describe the prior actual request contracts. The selected-chain and typed virtual-state references are `consensus/src/model/stores/{selected_chain,virtual_state,utxo_set,utxo_diffs}.rs` and `consensus/src/pipeline/virtual_processor/processor.rs`. The bounded sparse/cold test journal and its private format are independent Blood laboratory mechanisms, not a claim of byte compatibility with Rust's RocksDB layout or complete upstream flow equivalence.

## Verified isolated run

Both source checks pass (419 live and 407 cold staged files); VM/native release tests 8/8 each for the live package and 3/3 each for the cold package. All 20 external compiler authority probes refuse (10 per package). Lint completes with inherited advisory messages only. Exact previous producer, archive readers and discovery executable hashes were reused; new requester and separate cold reader built natively. Five actual seed discovery exchanges and eight actual archive connections pass; two sparse seed SIGKILL cases and one cold successor SIGKILL. Seventeen distinct fresh cold process checks (twelve corrupted/missing/forged/stale input negatives, final stale-high refusal and the valid status/crash/inverse cases) pass with no network listeners. These are laboratory tests against original public historical data, not current-network synchronization.

The observed complete receipt is **201,292 bytes and 158 observations**. Its private retained capture SHA-256 and run-specific identity/pins are listed in `VERIFICATION.json`. Independently decoded original high contains exactly 108 files. The separate inverse copy has exactly 156 files (155 immutable objects plus one active pointer). The inverse returns to all 203 typed original rows, identical typed digest and MuHash, and identical 69 forward / 69 reverse selected-chain keys at height 68. The original high 422 rows / height 108, both receipt objects, and two server journals stay unchanged. Every source receipt and physical pin can be rederived by the inspectable rerun.
