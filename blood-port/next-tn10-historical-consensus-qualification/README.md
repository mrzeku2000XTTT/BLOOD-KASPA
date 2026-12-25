# Native original Custom450 historical chain-qualification evidence

North Star: an independent native Blood implementation of the same Kaspa
protocol, not a wrapper. This package composes previously checked
transaction admission, historical DAG reconstruction, sequence commits,
virtual sibling reorganization, logical lane versions and SMT branch
transition evidence. It produces a private, read-only archive
qualification receipt. It does **not** publish consensus status or grant
current TN10 admission.

The reference is pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. The original immutable
Custom450 archive (`goref_custom_pruning_depth/blocks.json.gz`, SHA256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`)
is a Devnet test corpus with K=20, finality=200, pruning=450 and explicit
`skip_proof_of_work=true`. This is **not a public TN10 peer transcript**.
The observed candidate's declared pruning point is row206, sample row602,
and those do not prove processor adoption of the pruning point.

## Actual scope

- Read an external 437,582-byte source-bound KBQUAL01 suffix, never embed
  that fixture into the production program. The exact canonical roster
  includes 693 headers (genesis through sibling row692). Parse, hash,
  uniqueness, topological level-0 parent resolution, original first-parent
  ranking, all-blue mergesets, exact original GHOSTDAG blue work/score,
  timestamps, DAA and PMT windows, pruning samples and declared points
  are reconstructed in Blood using the earlier pinned scalable math.
- Independently extract, compile and run the **actual upstream**
  `expected_header_pruning_point`, `is_pruning_sample` and
  `finality_score` methods with minimal reference adapters, checking
  every post-genesis original row (692/692). The chain qualification
  condition order is documented in upstream `verify_expected_utxo_state`:
  UTXO commitment, KIP-21 sequence commit, coinbase, pruning point,
  selected first parent and all own contextual transactions. KIP-21
  recomputation is unconditional in that pinned method; version2
  is the pinned `BLOCK_VERSION`, **not** an inferred network activation
  from an unrelated historical Crescendo test flag.
- Compute actual fixed existing nonce pre-PoW hash and work for the
  exact six rows 688,690,687,689,691,692, without discovering or changing
  any nonce. All six work values **fail** their original declared target.
  Compare each against the independent existing Python/cSHAKE/BLAKE2b
  oracle. Preserve the corpus's explicit skip setting; never generalize
  that exception to a network block.
- Bind the sealed transaction admission of row691 to its actual selected
  parent row688, ordered accepted source blocks [688,690,687,689], DAA690,
  exact original source transaction index/ID/full hash/fees, original
  1158-row parent to 1164-row child UTXO commitment, five accepted source
  transactions, three excluded nonselected coinbases and no ordinary
  source declines. Source fees=5, own fee=1; exact four coinbase payout
  amounts=44000000001,44000000001,44000000001,44000000002 sompi. No new
  script or signature implementation: reuse the opaque admission.
- Recompute and bind the earlier private source-exact archive
  acceptance, sibling UTXO diff, selected-chain index (same-root sibling
  switch changes index), KIP21 sequence commitment, logical lane store,
  branch and prune-intent receipts. Reconstruct the exact 71-header
  selected-chain compact witness parent688 back to row487; two active
  parent lanes, 410 logical versions and 205 leaf-update markers.
  Require six surviving physical branch positions per sibling, while
  keeping physical authorization false. The prior narrowly bounded
  synthetic depth255 mismatch remains a fail-closed diagnostic, not a
  consensus change or network vulnerability claim.

No higher-level parent proof/complete header validation, block-depth
execution, adopted pruning point, full prior body execution, or all
693 fixed PoW checks are claimed. No physical mutation, full node, mainnet,
signer, key, peer dial, current status or trusted current history is
introduced. The native archive scope is local historical evidence;
current real canonical body remains refused for missing authenticated
predecessor/DAA/sequence/SMT states.

## Native public API
```
kaspa.archivequalify.review_bytes(admission, parent, prior_rows, merges,
                                  child, qualification_bytes)
    -> Result<Qualification, Error>
kaspa.archivequalify.report(qualification) -> Report
kaspa.archivequalify.current_authority(qualification) -> Err(Authority)
kaspa.archivequalify.review_current(current_wait) -> Err(Authority)
```

`Qualification` has private report state. Archive report booleans are
archive-specific; no caller-controlled authority bit, no physical-write
capability. Admission and all predecessor receipts are recomputed in
the appropriate existing private producer API, not constructed from a
caller boolean. External source suffix exact content hash is required.

| Receipt | SHA256 |
|---|---|
| source suffix | 438f78a377f459062a3cc976dc602b32660f30b6bb120ac4b1b2a17ff077574c |
| canonical header roster | d4b894532232c80f0ab76ef9ed819f2b235e8a393c2042f491ebf2e8d18a36e4 |
| measured source PoW roster | f493608505b669b052847c01e8ec37615de15ab08257ac223133c134ce60780d |
| accepted archive order | 1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e |
| atomic sibling diff | d49888f4ddeb7496afee79e514254cb676cb3c89400bbb8dd58977852c4e8b4b |
| selected index plan | 4bc7c17def498f7e71113ced01e7f861e3961489ea4f8dd17a53a4c3d1ee151b |
| KIP21 sequence | c58d779cc5a2aef0cb7ba08d21542beb7fa56191074b2401335fde55b305f9a4 |
| logical lanes | 8409dbbd2034e7c82ffcb7edf1859358fa6db06208e1d0ee74d3b8e876a40a37 |
| physical branch intent | 03e8934b170fb88b5509358bba9d6a95b5bcc0a03eb818c4ffc920be963636b4 |
| combined qualification | 0d0f1c9162ea64f62fc45c9d9370fea026ca4450a0b40b1244ea2badd9a08007 |

Parent UTXO root
`499d9e1403bf7c5bd2c0a845283772543a64e501276735dbe374b4960ee7032c`
and child root
`e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022`
are original header commitments, not synthetic outputs.

## Reproduce
With trusted local copies of the pinned original Rust repository and
the BLOOD-KASPA blood-port tree at the migration baseline, Blood
0.0.22, Rust 1.95.0, native Clang/LLD and locally available existing
oracle dependencies, run from this directory:

```sh
python3 -B make_qualification.py --repo "$BLOOD_PORT" --reference "$RUSTY_KASPA" --output ./qualification.bin
python3 -B reference.py --repo "$BLOOD_PORT" --reference "$RUSTY_KASPA"
python3 -B verify.py --repo "$BLOOD_PORT" --reference "$RUSTY_KASPA"
```

Run source-only `overlay.py WORKSPACE --repo "$BLOOD_PORT" --validation
PATH_TO_PINNED_ADMISSION_PACKAGE` for an isolated staging workspace,
not the original checkout. Existing exact dependencies are reused and
their bytes checked, including the recognized PoW and ranking package
aliases. The only previous-source adaptation is the already proven
row692 sibling extension to the private archive roster; scaled historical
math is namespaced and the prior known 5001-row cap is retained. No
changes to installed toolchain or remote project. The archival binary
suffix is deterministic from original sources; it is not required to
be committed.

The standalone recorded native verification passed 2/2 tests, check
and lint (zero findings), including full original archive computation,
mutated suffix refusal, and real current canonical body without
authenticated history refused. The upstream Rust results and measured
nonce checks are in `reference-results.txt`. The native log is
`verification-native.txt`. No VM test of this large combined harness
is claimed; the individual component verification receipts remain in
their packages. The common native25 integration is verified separately.
