# Native TN10 DAG context review

This connects existing **source-pinned, no-skip PoW checked captured headers**,
the local predecessor authority, GHOSTDAG parent ordering, and the previously
verified coherent hash-to-interval reachability bridge. It deliberately does
not declare an observed network header admitted. Reference remains Rusty Kaspa
v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`; no TN14 rules here.

`kaspa.tn10_dag_context.review(local,bundle,inputs,index,expected_source,target_id)`
requires the existing opaque LocalAuthority, VerifiedBundle and AncestorIndex.
It checks the independent source pin across exact inputs, bundle and index,
candidate ID and direct parents. The existing bundle has already rehashed and
checked each captured header's own declared-target PoW. That alone cannot
establish historical DAA, UTXO, or predecessor admission authority.

**Two distinct evidence paths:**

1. **Observed/conditional:** if each direct parent has a source-bound visible
   header (or is the known local genesis), compare exact declared Uint192
   cumulative work and hash via the existing Blood selected-parent comparator.
   The result is conditional because declared work is not necessarily
   independently recomputed from admitted history. No winner is asserted when
   even one direct header is missing. Reuse the prior bundle's conditional
   roster when its frontier/relative ancestry tests prove local membership,
   with independently matching selected parent. This roster is selected first
   followed by descending work, for the existing **numeric context**; it is
   not a complete GHOSTDAG colored merge-set or consensus acceptance order.
2. **Authenticated:** reopen the sole admitted local genesis's actual verified
   initial state, calculate real own work from configured bits (distinct from
   zero cumulative genesis work), construct and reopen canonical BGDAG010,
   then use the integrated interval/cover query. The retained root's
   reflexive relation is true. No captured row is added to this admitted
   snapshot. Any other relation returns unknown, **not negative**. All
   non-genesis authenticated selection and merge-set availability remain
   blocked, as does live admission. Exact missing header/status/frontier lists
   distinguish those independent blockers.

No runtime writes, public peers, keys, signer, funds, mining or public sync.

## Source-pinned tests

Compiled actual pinned Rust `find_selected_parent` and `SortableBlock::cmp`
against an in-memory work/hash test store (not an authenticated consensus DB).
An independent Python direct graph traversal computes local conditional
membership only when hidden frontiers permit it. Captured identities and
preimages are reconstructed from seven real rows of the existing public
TN10 archived capture: original indices 0,1,2,17,18,19,20. The test independently
checks exact header hashes, seals ordered input bytes with
`d78c0f48df665b5d162eb4e08c50f292686263ad2949e85385988f54b11355f2`,
then invokes the genuine existing Blood bundle/authority/index review.

- Four complete visible-parent rankings matched compiled Rust, including
  a two-parent **equal declared work** tie, resolved by exact hash order.
- Three conditional membership rosters (two singleton, one two-parent);
  row2 has both direct parents visible but refuses membership because
  hidden past differs. Other rows with missing direct headers have no winner.
- No captured row has a complete genesis-rooted graph or authenticated
  ancestry, selected parent, merge-set or admission. The only authenticated
  row is the actual isolated local genesis previously captured from the
  official loopback reference. Source mismatch and unknown target reject.
- Native: one full seven-row integration test passed with all seven review
  results, typecheck and lint clear. The same seven-row VM run refused at
  Blood's 64 MiB byte cap; this is an actual resource refusal, not a mismatch.
- VM: a reduced actual two-row input (original rows 17/18, independently
  pinned), one real target review with conditional selected/roster and
  no authority promotion; separate VM test checks the same genuine
  equal-work ranking from the native case. Both VM tests pass, clean
  check/lint. These are smaller VM proofs, not the full seven-row test.

Run with exact reference source and native Blood 0.0.22 toolchain:

```sh
python3 verify.py --rust-root /path/to/rusty-kaspa-v2.3.0
```

See `native_full_verification.txt` for the full native receipt and the original
VM capacity refusal, and `verification.txt` for the successful reduced VM run.

The optional `overlay.py` composes the review into a throwaway prior
`tn10-unified-candidate-review` staged command, adding separate conditional
selected/roster and missing frontier fields while preserving all durable
candidate write barriers. It expects a fully hydrated prior staged workspace,
not a sparse source checkout. No existing source is modified. The overlay
was applied to a fresh source-only copy of the prior verified hydrated
candidate-review workspace: `blood check native-acquire` and
`blood lint native-acquire` both passed (see `overlay-verification.txt`).
The optional integrated CLI itself was not rebuilt/executed in this run;
the underlying complete native review was executed by the seven-row test.

## Remaining authority barrier

Local admitted state contains genesis only. Full current TN10 predecessor
chain/pruning authority, authenticated cumulative work and actual GHOSTDAG
colors, complete DAA/PMT, body/commitment and UTXO acceptance, durable current
state import or independent genesis-to-tip synchronization are **not**
established. The bounded diagnostic cannot bootstrap trust from a current
capture and does not claim a live running fully rewritten Blood node.
