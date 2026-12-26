# Retained trusted pruning metadata: cold-cache header context replay

Blood 0.0.22, Rusty Kaspa 2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04. Exact original Custom450
Devnet **skip-PoW archival lab** only. New separately staged extension
of the frozen scalable proof, compact descriptor and trusted window
cover modules. No current network, mining, signing, payment,
consensus storage writes, or real ordinary current admission.

## Why this gate is distinct

A complete genesis-rooted archive replay succeeded earlier, including
real local native header/body transport for 115 actual original blocks
and every original signature/fee/accepted state through row320. It does
not establish that the smaller retained descriptor and trusted metadata
can bootstrap the same numeric windows on a fresh syncee.

This module independently binds the actual original canonical 3,056-row
source, actual compact point206/relay657 descriptor and reconstructed
raw exact trusted metadata77 into a **cold window cache-miss verifier**.
It uses the actual original selected-parent and ordered merge context
from independent complete source GHOSTDAG verification. It does not
claim to recompute full new GHOSTDAG from a physically pruned database.
Instead it requires available exact contextual prerequisites, follows
the actual retained trusted metadata references, checks exact DAA/PMT
sample membership and verifies the known header's numeric fields against
its original source identity. Full source is a trusted fixture oracle,
not a replacement for missing runtime metadata.

- Reconstruct the compact descriptor rosters and recompute per-level
  geometry before using them. Bind sealed TrustedCover and CheckedCover
  to the same source/point/relay/metadata wire. Recheck every trusted row's
  original canonical bytes and exact raw GHOSTDAG, not caller flags.
- Apply actual upstream trusted-sub-DAG linking rule: omit unavailable
  blue/red/anticone references; missing selected parent becomes ORIGIN
  even if a separate proof level contains a header. Track omitted map
  references and origin fallback count. Proof-only GHOSTDAG data or
  header-only sequence tail are not assumed independently trusted full
  numeric context. Fresh numeric replay uses exact linked trusted
  metadata only and does not substitute full-source context for a cropped
  selected-parent walk.
- Independently derive the actual original low206→high320 selected chain
  and exact ordered antipast range (selected parent and ordered mergeset
  excluding the low's inclusive past; append high). Require exactly the
  actual original DAG-past difference and independently measured order
  pin from the prior real local body transfer. No fabricated headers.
- For each new candidate, require actual direct parents and original
  independently reconstructed GHOSTDAG merge references already in the
  numeric view. Derive DAA increment and rebuild cold bounded sampled
  heaps directly down linked selected-parent metadata. The initial
  mergeset is processed in full; later mergesets stop if sampled work
  can't enter a full top-K heap. Reaching genesis is valid for genuine
  short history. Reaching ORIGIN with too few samples is **insufficient**;
  full heap or proven work floor can finish. Reuse exact previous
  sampled-target and centered PMT arithmetic; compare exact original
  window members as well as bits, score and PMT.
- Stop the first unsuccessful header check, never promote a failed row
  to the next header. A separate explicit **reference supplement**
  constructs the entire genuine original ancestor closure of the
  point/anticone from the independently pinned full archive. No
  additional incoming descendant is accepted as prestate. Derive exact
  GHOSTDAG for this source, rebuild the same linked metadata and replay
  the exact ordered range. This is a conservative complete supplement,
  not minimum network data, an upstream wire rule, or a claim that a
  current node needs the same history. It is archival-only proof of
  which prerequisite class was absent.

## Genuine original retained-path result

Exact compact descriptor from previous independently reproduced Rust
builder algorithm on known original retained header graph:
471 references, 175 unique headers, level0 contains 169 rows beginning
at row34; this is a reconstructed compact projection, not actual original
pruned database emission or remote proof. Trusted original metadata77,
50 original point/anticone+header-only entries, actual V11 metadata
reconstruction separately verified. Linking removes 54 merge/size map
references and sets four selected parents to ORIGIN.

Actual ordered received range115, SHA256
60bdb312846c034befdbb833dce565007f78fb3ac6f62a66fbb4c655962533f7
matches the previous actual native wire replay. In the initial retained
view, original rows204 and205 are already trusted. The **first new
header, row211**, stops before being admitted:

| Check | Native actual result |
| --- | --- |
| DAA sample count | 32 of 32, exact membership |
| DAA walk | 22 mergeset steps; verified work floor |
| Actual/derived DAA score | 206 / 206 |
| Actual/derived compact bits | 505090863 / 505090863 |
| PMT sample count | 7 of the original 20 |
| PMT walk | 25 mergeset steps; reaches ORIGIN too soon |
| Full reference PMT | 1231006606918 ms |
| Derived retained PMT | unavailable, correctly refused |

Missing 13 original PMT sample identities include 11,19,31 outside
the entire compact level0 roster, and others retained as proof-only
headers but absent from the linked trusted GHOSTDAG traversal. The exact
model refuses to pretend that those headers supply a complete PMT cache.
This is a result of the historical tiny DAA/PMT configuration and pure
cold-cache model, not proof of a defect in a current official Rust node.

The explicit original ancestor supplement adds **134 original genuine
rows** to trusted77, resulting in 211 verified original prestate metadata
rows. No additional original incoming descendant is included. The same
native cold-cache verifier then finishes all 115 actual original ordered
rows: six are already trusted and **all 109 new numeric contexts** match
the original reference DAA/PMT, exact sampled identity and timestamps.
No external peer, mining or new source material. Actual reference-only
success does not imply production non-genesis state adoption.

- Baseline independent and native digest:
  badd9674f3e3bda553bca86edb00f88334c3cad9d97a6e86331c7f485866a7c1.
- Supplemented context replay:
  a03052404931f71d8b840486d03916396e9173cd708de61baeb39585cc613f6e.
- Overall source/descriptor/cover/wire/range/complete outcomes digest:
  25d45fc24127c507eab8ff81a68d436e2c9ff5684a2ce575c62fadaadacd7f66.

Original point206 accepted-past UTXO commitment
1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1
and original high320 commitment
7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1,
along with their exact original header sequence commitments, are bound
into the returned opaque receipt. This module does not itself validate
or write transaction bodies/UTXO state. Optional separately staged
ibd_bridge.blood.source consumes both the opaque actual native
archive-ibd Proof and this retained receipt; it checks exact state
commitments, actual observed order/count, independently expected
digest and all scope flags. A compact trusted-only failure remains
visible even when a complete archival reference supplement succeeds.
The bridge is separately built by its integration consumer; no actual
body replay rerun or bridge integration success is claimed by this core
runner. No current admission issuer.

## Reproduction

Python generator reuses the exact independent sets/original-stream
trusted cover oracle, independently derives actual IBD range and compact
level0 set from original source, and uses a min-heap cache-miss oracle
instead of Blood's sorted bounded vector. It compares the actual prior
IBD receipt's order pin and low/high original hashes. Entire first
refusal, supplementary roster and all 109 checked contexts are hashed,
including actual sample lists, steps, termination reason and values.

    python3 generate.py --check
    python3 run_tests.py /path/to/blood vm
    python3 run_tests.py /path/to/blood native
    python3 run_tests.py /path/to/blood privacy

**VM 1/1, native 2/2, check/lint zero, three external privacy refusals**,
deterministic generator check. Native uses previous immutable 3,056-row
source and prior exact archived metadata fixtures; no new large fixture.
Reference-only tests refuse wrong source and out-of-order range. VM
checks actual missing-selected-parent and missing merge reference
linking semantics including ORIGIN/Genesis distinction, not a large
archive replay. Native proof passes entire independently computed
reference transcript; one synthetic VM linkage test.
Privacy: external forged retained literal, unauthorized raw cache
walk, and foreign report write all refused.

Pinned primary Rust source:
- consensus/src/processes/window.rs: build_block_window, push_mergeset,
  sampled_mergeset_iterator, BoundedSizeBlockHeap.
- protocol/p2p/src/convert/model/trusted.rs: build_trusted_subdag.
- consensus/src/processes/pruning_proof/apply.rs: applies verified proof
  and linked trusted metadata; proof-only GHOSTDAG metadata differs.
- consensus/src/processes/sync/mod.rs: antipast_hashes_between.
- consensus/src/model/stores/ghostdag.rs: consensus_ordered_mergeset.
All from https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04.

Bounds inherit previous 3,056 original source rows, max4,096 proof
rows/65,536 references and existing checked metadata limits. Original
archived skip-PoW scope only. Actual non-genesis current proof,
historical full authenticated selected-chain/retained state, live
KIP21/UTXO import and ordinary current admission remain unavailable.
