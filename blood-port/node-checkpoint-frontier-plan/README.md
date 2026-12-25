# Actual combined checkpoint + verified archive frontier plan

A separate pure Blood integration package binds the **latest actual
P2P→RPC combined-process authenticated genesis capture** to the DAG
agent's actual bounded current-TN10 verified archive frontier planner.
This is offline planning only, not continuation of the fresh live
reference chain, full history authentication, IBD, body fetch or
transport send.

The source-contained small fixture consists of the exact newly obtained
four response envelopes from successful actual v11 combined process in
`../node-p2p-rpc-checkpoint-loopback/VERIFICATION.json`. That run
received the four real response envelopes from official Rust reference,
then fed those same bytes into native Blood RPC in the same executable.
Here the offline harness rechecks the exact combined source/receipt
hashes, process success, isolated loopback evidence, every raw frame's
canonical expected byte identity and SHA-256. The adapter itself
calls actual `kaspa.checkpoint.bootstrap(c)` to reverify genesis,
not a caller-provided authentic flag or assertion. Its private anchor
is the genuine replayable genesis-only checkpoint, with no pending
or observed later pairs.

`create(anchor,bundle,input,visible,batch,first_route)` then invokes
the **actual existing** `kaspa.tn10_frontier.prepare` on opaque
independently proof-verified archive bundle plus exact committed input,
followed by `reveal_rows` (only already verified pool indices) and
`make_plan`. The two witnesses are deliberately separate: configured
genesis authentication does not authenticate a history linking the
251 archived real PoW headers to that genesis. No reconstructed
missing parent or fake context.

The composed plan requires all full-context, live-admission and
IBD-ready counts to remain zero and checks each row's prior status,
processing pruning, historical clock, DAA/PMT windows and IBD/body
authority flags remain false. It independently decodes each dry-run
envelope through actual pinned peerstream and peersync payload
codecs, requires exact RequestRelayBlocks field10, nonzero route,
matching ordered missing direct IDs, no response route and
`transmission_allowed=false`. Exposes only a read-only bounded
offline plan, genesis checkpoint image, summary and typed dry-run
batches. Zero transport handles, network capabilities, writes to
consensus, arbitrary trusted flags or peer calls. No new body fetch,
live admission, mining, signing, funds or submission. Higher-level
and pruning-only references remain separate unresolved-history
intent, not sent as relay requests.

## Actual proof and expected results

This integration uses the DAG agent's independently pinned original
two/251-header source fixture and previous real non-skip PoW proof
module, with original source claim pins and historical observation
times. Native full251 test opens genuine existing proof bundle once.
It does not manufacture any additional real header, body or context.
The full source fixture functions are staged directly from earlier
verified test source with only namespace relocation, avoiding a
duplicate megabyte fixture in this package. Existing source untouched.

Two-header fixture: actual 36 unique missing references (3 direct,
32 higher-only, 1 declared pruning reference). Full actual 251-header
fixture: 42 unique (5 direct, 36 higher-only, 1 declared pruning
reference), 247 immediately direct-parent-ready local rows, zero
complete authenticated context/body/live admission. Exactly three
canonical dry-run field10 request batches with route IDs
305419896..305419898, nested payload lengths 72/72/36 and full
envelope lengths 81/81/45, individually byte-identical to independently
generated prior scheduler oracle. The authenticated genesis checkpoint
image remains byte-identical before/after planning.

The harness stages prior exact production source and deduplicates only
byte-identical consensus primitives as the original scheduler runner
did. Only temporary dependency manifests adapted to reuse the actual
canonical envelope codec, exact prior IBD session and pure checkpoint
logic. 79 exact source/proof fingerprints in `SOURCE-SHA256.txt`.
Fixture manifest records actual combined and scheduler receipt hashes,
genesis, ordered bundle pins, prior independently calculated full plan
digest and expected exact wire batches.

Reproduce with pinned verified Blood 0.0.22 and native Clang19, private
workspace-backed TMPDIR:
```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_frontier.py --blood /verified/blood --native
```
The native lane includes actual 251 proof fixture; VM exercises actual
pair and genesis capture because of the previously observed interpreter
allocation limits on the full251 case. No external network or executable
reference required by this module. Original pinned source: Rusty Kaspa
v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04, exact P2P
messages schema; prior verified `tn10-frontier-scheduler`,
`tn10-header-bundle-context`, `tn10-window-history-bootstrap` and
`peer-sync-checkpoint` modules.

### Recorded verification

**2/2 VM and 3/3 native tests, check OK and zero lint findings in both
lanes.** Actual newly captured combined genesis reopens and tampered
capture rejects. Actual 2-header independently proof-verified pool
validates exact committed input and rejects altered preimage. Actual
251-header native proof+planning test reuses original oracle input pin,
checks every explicit row authority gate, independently re-decodes all
three canonical dry-run messages, compares their exact bytes, verifies
all 42 missing references and 247 direct-ready rows with zero complete
authenticated context, IBD or live-ready counts, and confirms the
checkpoint image stayed identical. Zero transmission. No full
consensus admission or live sync inferred. Source-only package, no
staged duplicate large fixture, build cache, binary or scratch retained.
