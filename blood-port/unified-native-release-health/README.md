# Unified native CLI: release version and recorded health

Exact additive source stage of the already tested actual native
unified readiness CLI. Its prior status command is byte-identical
except the entry dispatcher: no prior archive replay, acquisition,
current state validator, storage, or network path is rerun here.
New commands:

    reader version
    reader release-health VERIFIED_UNIFIED_STATUS VERIFIED_SCOPE7_PROVENANCE VERIFIED_CURRENT_IBD VERIFIED_SCOPE7_LIFECYCLE --recorded-receipts-only

The release interface source-pins exactly four previously measured
inspectable JSON verification receipts, reads bounded regular files
without following symlinks, verifies SHA256 and uses the previous
native bounded JSON parser. It checks each original scope7 high and
inverse provenance report against the actual prior native status,
then latest independently typed recorded lifecycle result and exact
current32 existing import prerequisite diagnostic. No duplicate
consensus checks or authority issuer. These are recorded snapshots;
archive must be rechecked before use, current not refreshed here.
The original actual status command remains available to reopen
sources independently.

Version labels distinguish implementation BLOOD-KASPA with pinned
Blood compiler0.0.22 from upstream Rusty Kaspa reference2.3.0
(commit2607c4629fe3eddad4e957247c6955358fc96e04). Reference RPC
API version/revision are1/1, not a negotiated or implemented complete
live RPC service. Original Rust GetCurrentNetwork returns NetworkType
(lowercase testnet); explicit configured network ID testnet-10 is
separate. Network not active, no public peers. Original GetSyncStatus
requires recent and connected sink AND no transitional IBD; this
local recorded scope cannot establish those facts and isSynced=false.
No running live RPC server; server version, P2P ID, mempool sample and
virtual DAA score are unavailable/null (not default current values).

Health archival_ready_current_blocked is the latest verified pure
recorded lifecycle stage. High/inverse provenance and lifecycle pins
are distinct and use same mixed source receipt. Current gate
MissingCurrentPredecessorAuthority / MissingPoint / UnadoptedPruning
and first original IBD prerequisite AuthenticatedPredecessorAndPruning
remain explicit. Current32 frontier missing direct5/higher41/
declared pruning1 are the top-level captured frontier counts, not
the separate one exact missing authenticated direct source reported
by current import status. Archive is Custom450 original skip-PoW
historical only; the two network scopes never combine.

## Reproduce

    python verify.py --blood /verified/blood --scratch /private/new --receipt /private/verification.json

Requires pinned Blood0.0.22/LLVM19/Clang19, original Rust source and
the four inspectable previous source-only receipts. No previous
actual private raw captures nor any native role executables are
required for these two new commands. Test runs under isolated
user/PID/network namespace, checks exact source-based expected
version/health results and refusal of altered/swap/unauthorized
receipts; no writes. It intentionally does not re-run the earlier
heavy actual status command. Native/VM parser tests retain base.
Source-only; no live RPC, state write/discard, keys, funds or
public peer/network.

## Measured

Actual native 10 fresh version/recorded-release-health cases pass,
including exact original source semantics, two full repeat health
reports and seven refusals for individually changed four receipts,
swapped receipt type, missing explicit recorded-only marker,
version extra argument. Original inputs and authorized copies
unchanged. No new archive replay/current readiness run, no peer or
listener. High422 UTXOs/height108 scope7 provenance cb4eea71…
lifecycle699f81e2…; inverse203/68 provenanceabf7f9d7…
lifecycledb36e760…. Exact current32 missing predecessor and no
current state authority. Check/lint clean, VM4/4/native4/4 and
two external compiler privacy denials. No raw capture distributed.
