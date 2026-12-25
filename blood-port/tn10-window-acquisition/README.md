# Actual TN10 predecessor acquisition and renewable partial-window identity

Blood 0.0.22, Rusty Kaspa v2.3.0 pinned commit 2607c4629fe3eddad4e957247c6955358fc96e04. This is offline bounded evidence continuation over genuine existing public headers/body fixtures, not a live peer, full contextual validator or authenticated current consensus cache.

Source rules: [relay request handling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/handle_requests.rs), [relay flow](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/flow.rs), [sampled window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs), and prior verified Blood modules tn10-frontier-relay-intake, tn10-frontier-scheduler, tn10-header-bundle-context, tn10-window-checkpoint and tn10-numeric-window-service.

## Workflow

- start: bind exact opaque verified source bundle and independently expected source pin; select stable target header hash. All provided header rows in this lane become visible in the frontier scheduler, preventing hidden-pool evidence from masquerading as delivered runtime history. Initial checkpoint regenerated through the existing window proof-evidence adapter.
- receive: delegate strict outstanding-response route/order/identity, body-merkle and fixed declared-target proof checks to relay intake. It stages only; latest committed target checkpoint stays unchanged. Cannot save a recovery wrapper while uncommitted staged responses exist.
- extend: copy opaque relay session, apply its exact independently pinned source expansion with only staged requested header identities/bytes, preserving old relative order. Rebuild the conditional DAA/PMT partial checkpoint of the same target hash at its new ordinal, bind renewed frontier plan through numerical service's actual evidence handoff, and atomically replace source/session/checkpoint only after success. Report exact before/after anchors, conditional links, observed sample additions/removals and frontier/deficit changes; no monotonic history assumption. More complete graph can revise earlier conditional suffixes.
- inspect, plan, outstanding, verified_checkpoint expose derived readonly evidence usable by later pipeline stages. They never provide a full numeric cache or accepted consensus status.
- save: canonical recovery bytes KBWAC001, exact source pin (32 B), latest inner checkpoint pin (32 B), stable target hash (32 B), route high-water u64 LE, batch size u64 LE, inner length u64 LE, canonical KBWCP001 fixed-proof checkpoint bytes. Max 262,400 bytes. No stage/socket/state persistence duplicated; caller stores bytes with independently obtained latest file/source references.
- resume: requires genuine opaque reverified source bundle, independent latest recovery SHA/source pin, exact canonical inner checkpoint restoration, same target hash, and next route greater than persisted high-water. Retires earlier route IDs and reissues only current frontier work; no uncommitted replies restored. Caller must persist source bundle bytes separately and prevent rollback by selecting independently recorded latest recovery identity. Content hashes detect corruption/re-pinned mismatch against original evidence; stale but formerly valid file is not automatically recognized absent independent latest-pin authority.

Every current-history/pruning/status/window-import/live-admission flag stays false. Real canonical proof evidence and body-merkle match cannot authenticate expected DAA bits, PMT, previous state, or current processing pruning authority. No fabricated complete context.

## Genuine existing evidence and exact partial progress

The prior independent public source archive contains 251 header projections and first ten actual full bodies. Relay wire fixtures are **independently reconstructed protobuf envelopes carrying those genuine original data**, not claimed live network captures. The native test reuses exact real body/PoW evidence through strict intake; no search for new nonce/headers. At restart row6's response envelope is rerouted from 401 to fresh route 402; actual canonical header and body bytes stay unchanged. This is an offline route simulation.

Target original capture row8, exact hash 7c5de0d41b43cad54969d76a1cca09430ea838dfb6a02251f570d5451cf7e577:
- Start source [8], ordinal 0; no observed predecessor suffix; pending actual requested row7 route400.
- Accept real row7 under route400, expanded verified source [7,8], ordinal 1; conditional selected-parent links 1 and new anchor row7, still missing actual row6. Latest conditional checkpoint identity b13d6ecd1b5d9f1e09c56b1d30259fe60fed7e6ff295654755a426f4144defac.
- Persist and discard session, restart at route402 (old high-water 401). Same exact checkpoint pin, new recovery identity. Old route401 reply rejected; actual row6 body reused on route402 only.
- Accept independently pinned source [6,7,8], ordinal 2; conditional links 2, anchor row6; actual missing direct frontier [4,5]; fresh routes403 and404. Checkpoint identity c3290fbc4a7d6dbd0d6b8f953ff02ebd2222de4919d2ce31fe240d22cafdb037; recovery SHA aa657b840c8b2d4cb9ffd35c680f867d6fa245b582ff57a6bc0589d11d2ad44c.
- DAA 658139608–610 does not cross rate-40 or rate-100 sampling boundary. Actual acquired observed DAA/PMT samples remain zero, deficits 661/150 and 27. This is measured missing-history progress, not a claimed retarget or PMT sample acquisition. Available full-body archive does not reach a later rate boundary.
- Second actual scenario target row2, first route600 requests rows1 then0. Wrong sequence rejected, both actual bodies checked, expanded [0,1,2] retains four unique external direct references across unknown pasts and conditional suffix remains unresolved. No fabricated complete mergeset.
- Six independent binary recovery fixtures are persisted under fixtures/ with original source pins, source row indices, checkpoint and recovery SHA digests, route high-water, partial reconstructed context and external IDs in source-receipt.json. generate.py independently recomputes canonical header BlockHash, source pin, direct graph-set closure, ordered partial sampled suffix and exact checkpoint encoding using original projection and confirmed prior relay/proof receipt hashes. No rewriting older source packages.

## Verification

Run generate.py and run_tests.py with verified Blood 0.0.22 binary, vm or native (native LLVM/clang19). VM covers real single-header checkpoint save and restart, original exact row7 staged relay evidence, wrong route, recovery payload/digest/identity negatives. Native adds actual two sequential acquisitions with route retirement and exact restart binary comparison, and actual two-response mergeset acquisition. Six independent persisted fixtures and generated test sources regenerate deterministically.

No live sends, mining, nonce search, keys, signing, actual transactions/funds, publishing, or earlier source edits.

Final verification: Blood check passed, lint zero findings, VM 3/3, native 5/5. All six persisted binary recovery fixtures, generated fixture/test fragments and source-receipt.json regenerate byte-for-byte.
