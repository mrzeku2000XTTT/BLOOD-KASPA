# Scope 7 cold archive provenance API (Blood-native)

A small additive, read-only boundary for a future unified coordinator. Reuses
the exact frozen `archive-scope7-cold-inverse` native source and the existing
`archive-scope7-cold-rpc/cold_audit.blood` immutable source audit. It does not
implement a new node, acquisition route, archive store, RPC listener, current
history adoption, or consensus authority.

## Public coordinator contract

All in `kaspa.archive_dynamic`:

* `Scope7Expected` specifies scope 7, typed
  `Scope7Origin.RecordedMixedArchive`, externally expected active revision 1
  (verified original row 320) or 2 (inverse row 211), exact old/fresh receipt
  SHA-256, mixed identity, source-receipt digest and active joint generation.
  `Scope7Paths` specifies the retained local prefix, old sparse and new
  complete receipt prefixes, original row-319 companion, and scope-7 joint
  journal prefix. The request and public report are plain data, not authority.
* `open_scope7_provenance(paths,expected)` requires Fs and returns a sealed
  `ColdArchiveProvenance` or a typed `Scope7Error`. It checks the exact
  active domain/digest before expensive validation, reopens the independently
  pinned old/fresh receipts, original local and companion bytes, and the
  original archive state replay. It then independently reopens every expected
  historical joint generation, validates the active revision, typed root,
  sequence, row count, selected-chain height and reverse-map membership, and
  both receipt/source content pins again. It does not dial a peer.
* `scope7_provenance_report(view)` returns a **snapshot** of the actual
  binding and historical state. It is not proof that the pointer remains
  current in another process. `recheck_scope7_provenance(view)` revalidates the
  exact source receipts, all physical generations and active pointer against
  that same sealed view **before coordinated use**; it refuses changed state
  rather than silently returning a different generation.
* `scope7_request_current(view)` explicitly refuses with
  `Scope7Error.CurrentUnavailable`. No typed live acquisition or
  `Scope7CurrentAuthority` mint exists. Scope-6, live-peer, and current
  origins are distinct from scope-7 archival provenance. Public flags explicitly
  say historical, original skip-PoW, recorded mixed, no redial, no all-live
  receipt, no public network, no trusted pruning adoption, no current
  admission or current-state write. These describe this evidence boundary,
  not the global network/synchronization state of any future coordinator.

The domain-separated `KBDPRV01` report digest binds the exact old/fresh
receipt, mixed/original identities, source receipt, route, local/complement,
graph/body, point, block, root, sequence, checkpoint, active/state/previous
joint generation and selected path, followed by little-endian scope, revision,
row, UTXO count, selected height and original observation/body counts.
It is independently derived by the verification script from the prior actual
run receipt and original public archive source metadata.

The read-only stage removes the existing root candidate and inverse writers,
and retains no native live acquisition, network entry or direct Net service
usage. Its root capability row is only Fs/Process/Stdio/Env; the API functions
need Fs for reading. The sealed view and current-authority type are private
internally. No raw or compressed observed capture is included.

## Tested

Against the retained verified scope-7 high and independently inverse copy
from the earlier actual native peer experiment, without any new peer
connections, raw-capture input, or copied/recreated store:

* Active row 320: 422 typed UTXOs, selected height 108.
* Inverse row 211: 203 typed UTXOs, selected height 68.
* 12 real native read-only process checks: 2 positives and 10 refusals
  (wrong scope, live origin, current origin, unsupported revision, stale
  expected active pointer, wrong old/fresh receipt pins, wrong mixed identity,
  wrong source receipt, retired high pointer on inverse). Both positives
  explicitly recheck the sealed view and refuse current authority.
* All 268 original receipt/physical journal files plus independent local and
  companion inputs remain byte-identical. Dedicated isolated PID/network
  namespace, only `lo`, no listeners and no peer redial.
* Compiler, 6 VM + 6 native tests, 7 compile-only external privacy probes.
  Lint completed with advisory messages inherited from bounded graph helpers.
  Three new focused VM/native unit declarations test scope/origin, revision/
  expected anchor, stale pointer/origin marker rejection. Remaining tests are
  inherited exact cold source.

The actual run summary in `VERIFICATION.json` has no observed raw source
records. Its run-specific expected pins are not embedded in the production API.
The original full historical validation and receipt bytes are required on
local disk to open the real proof; a digest/report alone is never authority.

## Reproduce

Use a preserved earlier actual run produced by the frozen
`archive-scope7-cold-inverse/test.sh` (or rerun that package in a new private
workspace first from the pinned public historical archive). **Do not use
mainnet/testnet node or wallet data**. This adapter does not rerun acquisition
or duplicate the prior store. It reads only its explicit retained archival
files and builds a small source overlay in a new work directory.

```sh
BLOOD=/absolute/path/to/pinned/blood ./test.sh /new/private/workspace /prior/cold-workspace
# Optionally supply the actual prior isolated run directory (default <prior>/run):
# ... ./test.sh /new/private/workspace /prior/cold-workspace /prior/cold-workspace/run-final
```

Pinned Blood 0.0.22 native LLVM 19, Linux with user/PID/network
namespace support, and Python 3. The test does not need the private capture
file or any external peer.

Source anchors: exact original historical reference is Rusty Kaspa v2.3.0
`protocol/flows/src/v10/blockrelay/handle_requests.rs` and
`consensus/src/pipeline/virtual_processor/processor.rs` plus
`consensus/src/model/stores/{selected_chain,virtual_state}.rs`.
The independent scope-7 private journal and provenance formats are this Blood
lab's own formats, not Rust's RocksDB format or full current interoperability.
