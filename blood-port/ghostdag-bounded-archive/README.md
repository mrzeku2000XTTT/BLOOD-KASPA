# Scalable bounded GHOSTDAG archive adapter

Pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`; Blood 0.0.22.
Native, offline, capability-free level-0 GHOSTDAG for a complete supplied
topologically indexed finite DAG. This is a **new** API; earlier
128-vertex GHOSTDAG package remains unchanged. New maximum **512 vertices**,
including genesis.

`kaspa.ghostdag_archive.color_dag(keys: [BlockKey], offsets: [u64], edges:
[u64], k: u64) -> Option<Vec<Coloring>>`.

`BlockKey` carries 32 raw hash bytes and 24-byte unsigned LE per-block
work; `Coloring` returns selected parent row, ordered blues/reds, score
and unsigned LE cumulative work. Genesis row zero's selected sentinel
is input vertex count, with score/work zero. K up to1024. Input CSR
has one range per row; require earlier parent row, unique keys, positive
work, no duplicate parent or ancestry-related parent pair, complete
graph rooted at genesis, no malformed offsets or overflow.

## Architecture

Inclusive ancestor relation is now bit-packed in `ceil(n/64)` u64 words
per row. This reduces ancestry memory relative to a dense byte table and
lets parent closure use word OR. Selected-parent context stores only
actual inherited blue peers and their anticone counts, clones that
context once per graph row; candidate classification checks only these
blue peers. Selected parent is highest accumulated work then raw hash.
Remaining merge candidates are complete strict past difference sorted
in ascending work/hash order. Reject candidate if its own anticone
would exceed K, existing blue peer count would exceed K, or merge set
already has K+1 blues. Return red in exact sorted order. Validate score
against inherited peer count and exact checked Uint192 work addition.

The standalone function assumes the caller supplies actual authenticated
hash, compact-derived own work and complete topology; it does not
validate headers/PoW, body, transaction acceptance, selected-chain
qualification, network, UTXO, pruning or higher-level GHOSTDAG.

## Independent actual archive checks

The Python oracle uses set ancestry and recomputes affected blue peers'
anticone counts, independent of Blood bitpacked relation and cached
count representation. It independently recomputes original canonical
header BLAKE2b identities, per-block target work via integer
floor(2^256/(target+1)), and checks all output scores/work against
original archived headers. Compare every selected parent, blue/red
ordered list, score and exact 24-byte work to Blood output.

| Corpus | Vertices including genesis | Last blue score | Last cumulative work |
|---|---:|---:|---:|
| Custom pruning-depth (through row220) | 221 | 216 | 131916881 |
| Go-ref 1060 tx entire archive | 266 | 264 | 131294064 |
| Go-ref no-tx 5000 prefix | 512 | 508 | 253948266 |

The first two graphs already include original ordinary transaction source
headers (custom row212, Goref1060 row207). This is **topology/work
evidence only**, not acceptance of their transaction bodies. All three
actual archive prefixes happen to be all-blue at their configured K.
Independent varied-work synthetic DAGs at K0/1/2/4/20 exercise red
coloring, ties, ancestry, and affected-peer constraints; max512 chain
crosses every packed-u64 boundary. Negative tests cover invalid keys,
zero work, duplicate ID/parent, cycle/missing parent, inclusive ancestor
parent pair, oversized K/graph, and full Uint192 overflow.

## Reproduction

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

**13/13 VM and 17/17 native**, no failures/skips/refusals; check and lint
zero. VM runs smaller actual corpus prefixes (41/25/25), synthetic
red/blue and negatives. Native also runs all three complete large
fixtures and 512-chain exact boundary test. Large tests deliberately in
native lane; no claim of VM monolithic scale performance. Input source
receipts include explicit archive configs, hashes, original identities,
every parent/work/expected field, and first ordinary transaction row
identities. No network, mining, nonce search, signing or funds.

Pinned sources: [GHOSTDAG
protocol](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs),
[ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/ordering.rs),
[work](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[ordered merge lists](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs).
