# Archive-only read-only RPC diagnostic adapter

Pinned official Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04. This provides typed local
archive diagnostic queries and separate current-request refused response
bytes. It is not an RPC server, wallet, public endpoint, fully compatible
GetBlock service or current TN10 index. No listener, peer calls,
publication, signing, mining, funds or real node-state writes.

## Exact recovered historical source

reopen_archive invokes the actual existing archive-pair cold re-opener
and the separate selected-header index re-opener inside the same fresh
validated disposable root. Their exact independent pair/index pins,
point, UTXO/sequence roots, active=false states and original archive
generation must agree. Independently re-read both fixed immutable UTXO
child files, no-follow and bounded, compare exact checkpoint/WAL pins,
invoke actual native journal.recover, compare its 198 original UTXO
rows plus terminal marker and canonical image pin. No arbitrary row list,
caller supplied synced/index-enabled flag or fabricated balance.

This is exactly the prior original public Custom450 Devnet skip-PoW
point206 archived source (source gzip b52e16ae..., true historical
checkpoint 85db2349..., original 68 selected-header index and actual
198 accepted-past UTXOs). Different network/profile than stable TN10;
the original fixed header failed no-skip PoW in its previously verified
source. ArchiveScope explicitly reports source hash, profile, paired
generation, index digest, point and root, current_synced=false and
current_utxo_index_available=false. ArchiveView is opaque.

## Diagnostic methods distinct from official current RPC

- archive_header returns exact selected archival header hash/preimage
  and declared roots plus official-schema **RpcBlockHeader** protobuf
  projection (all expanded parent levels, actual lowercase minimal
  blue-work hex, timestamp/bits/nonce/DAA/blue/roots/hash). Does NOT
  return a counterfeit full GetBlock response, transaction/children/
  GHOSTDAG verbose data, current block status or acceptance.
  Transactions requested explicitly -> BodyUnavailable because this
  selected header index does not expose transaction bodies. Unknown
  hash -> Unavailable, not a claim of global consensus absence.
- archive_locator delegates to previous independently verified, exact
  selected-only logarithmic locator. This is a local diagnostic, **not
  an official RPC method** or a substitute for GetHeaders/current
  virtual-chain/peer locator. Unknown and reversed endpoints refuse.
- archive_outpoint uses exact canonical compressed physical key and
  persisted value decoder on actual recovered archive snapshot.
  Original amount, script, version, accepting DAA, coinbase and
  optional covenant map to official-schema **RpcUtxoEntry** without
  invented verbose data. Missing is explicitly absence only within the
  immutable complete archived point snapshot; no current membership
  proven. This is not GetUtxosByAddresses, an address index, or wallet.

## Official response semantics, strictly current refusal adapter

Existing RPC lab's exact bounded Request/Reply type, envelope/query,
encoding and error helper functions factored source-only from frozen
prior protocol.blood; existing wallet/index schema checker reused
unchanged up to its transport/authority dispatch. Verifier checks the
extraction against exact prior source pins. No duplicate full RPC
stack or transport linked, no live endpoint. dispatch_current:
- GetSyncStatus: false (proto3 omitted false) exactly as previously
  observed official isolated reference. This is not a sync promise.
- GetBlock: official Rust obtains genuine consensus header/block and
  authoritative verbose data; missing block from fresh reference
  produced typed error. We cannot infer global absence for an unsynced
  current node or serve archival header as TN10 block. Typed local
  unavailable error distinguishes known archived header from unknown
  current data; wording deliberately distinct from official node's
  HeaderNotFound. Known archived header belongs to archive_header.
- GetHeaders: pinned official service explicitly NotImplemented, typed
  error. No local locator substituted.
- GetVirtualChainFromBlock: official service guards transitional IBD
  because current accepted transactions may be unavailable. This
  prototype has no authenticated current virtual state; explicit
  unavailable error, no fabricated empty chain and no claim active
  transitional IBD merely because unsynced.
- The prior official-source wallet/index request inspection validates
  read-only typed request schema. Native no-current-index case emits
  previous exact NoUtxoIndex error shape/message (service checks this
  before transitional IBD). That matches the upstream error contract,
  NOT an assertion that the prototype implements --utxoindex. Address
  return-history and mempool emit previous explicit unavailable errors;
  malformed/invalid requests distinguished. Unsupported/write methods
  refuse with no side effects.

## Independent tests

    python3 verify.py --source /hydrated/original/rusty-kaspa \
      --upstream /exact/stable-v2.3.0

Reuse prior original independent archive pair/index fixture generator
and exact Rust locator method test; official source/Protobuf schema
hashes, original prior observed official RPC response log and exact
prior wallet read-only fixtures pinned. Independently project 68 actual
selected header and 198 original UTXO messages, cross-check 8 header
and 8 UTXO projections against actual official protoc schema (not a
new full Rust converter/consensus executable). Compare native diagnostic
all 68 exact headers, known/unknown/foreign hash and scoped locator,
all 198 exact original UTXO values and explicitly missing outpoint.
Actual native archive/durable/index reopen is in a disposable directory
and current refusal responses independently schema-decoded. Verify
previous observed exact sync status, previous source-derived wallet
error cases, exact local typed current-unavailable response and malformed
controls; no official current positive archive block/UTXO result.

See VERIFICATION.txt. All current sync/admission flags stay false.
This is an additive bounded diagnostic/RPC groundwork; does not change
full release parity estimate or certify complete RPC feature coverage.
