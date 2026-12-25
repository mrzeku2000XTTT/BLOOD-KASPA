# TN10 window checkpoint and restoration boundary

Blood 0.0.22; immutable public data only. Source reference: pinned Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04). This is a bounded **durable evidence** format, not a full node database, trusted current DAA/PMT cache import, or live consensus service.

## Authority model

Three distinct canonical checkpoint tags:
- **GenesisOnly:** exact configured Testnet-10 immutable genesis bootstrap, canonical genesis header identity, empty special DAA/PMT windows, genesis UTXO commitment and sequence seed. It cannot attach to the distant current capture.
- **MetadataOnly:** conditional observed partial history reconstructed from the named ordered metadata projection. The source digest covers every field of every row, including parent order and pruning-point declaration. It is merely content addressing.
- **FixedProofBundle:** same partial-window evidence rebuilt only from an opaque previously verified canonical declared-target PoW bundle and its exact ordered preimages. Fixed proofs are real; they do not authenticate expected bits, PMT, predecessor acceptance, adopted processing pruning point, or current consensus state.

See pinned upstream [window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs), [genesis constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs), [block-window cache](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/block_window_cache.rs), and existing sibling modules tn10-window-history-bootstrap, tn10-header-bundle-context, genesis-bootstrap, pruning-proof-authentication.

## Format and restoration

KBWCP001: 8-byte magic, 1-byte evidence-kind tag (0 genesis, 1 metadata, 2 fixed proof), 32-byte source pin, little-endian u64 row ordinal and capture count. Genesis payload commits immutable fixture metadata, sequence and UTXO roots, exact special empty window sizes. Partial payload commits exact row and suffix anchor metadata, selected parent, ordered local strict mergeset/DAA/PMT candidates and observed samples including every recorded header identity/work/score/timestamp/bits/direct parents/pruning declaration, capacity/minimum deficits, missing-frontier and global missing-direct IDs.

- APIs checkpoint_genesis, checkpoint_observed, checkpoint_fixed_bundle return opaque private Checkpoint evidence. serialize yields bounded bytes suitable for storage by the caller. summary exposes readonly evidence flags and sample IDs. Source metadata pin domain is KBWME001.
- restore_genesis, restore_observed, restore_fixed_bundle check independently provided saved file SHA-256 and source pin, strict magic/type/row/count/size bounds, then **reconstruct from genuine original evidence and compare every byte**. No arbitrary file-deserialized values are elevated to trusted structs. Modified data, a malicious re-pin, truncation, extra bytes, altered source or mismatched evidence type all fail.
- The caller must preserve independently trusted source and checkpoint references and actual original evidence. SHA-256 cannot independently authenticate a peer. Fixed-proof restoration requires the prior opaque VerifiedBundle, not only a digest or cached file; if lost on actual process restart, reconstruct that proof bundle from original pinned header bytes via the sibling verifier. This package itself makes no network call or filesystem write and does not equate immutable evidence with a database transaction.
- assess_current_bridge reports explicitly missing authenticated selected-parent ancestry, complete current DAA/PMT caches and an adopted processing pruning authority. attempt_current_import refuses even for an actual pinned full-level genesis MLS comparison receipt, since the current sampled-window authority is absent. A future importer must construct an opaque validated consensus-history object; caller flags or source hashes are not credentials.

Bounded input: existing 512-row current captured context and 262,144-byte maximum checkpoint payload. Larger data returns Bounds, never truncates.

## Independent golden bytes, exact durable output

generate.py independently reproduces canonical header BlockHash, original bundle pin, direct graph set closure and sampled suffix through all 251 actual current TN10 capture headers. It checks the exact prior independent history receipt, serializes a second canonical oracle, writes and reads five immutable binary fixtures in fixtures/, and generates Blood comparisons against those exact bytes:

| Fixture | Bytes | SHA-256 | Authority |
| --- | ---: | --- | --- |
| tn10-genesis.bin | 289 | b892ab419afd6dd1a462bc9bcacd12ef5300020ad5e2177bcd0a9c099d1726fb | exact configured genesis only |
| metadata-small.bin | 1242 | 5cacc2b3905d38efb851dcb8008ead98d0e0f46937e7c11c7f0164138b8c1626 | six actual headers, conditional metadata |
| fixed-one.bin | 810 | 4bd32ada7afb72d585485212b91c6e747f0de8e85b6d8a5e1bf7c01a3ece3ff6 | actual fixed declared-target proof |
| metadata-full-latest.bin | 2682 | 965b675498a7bb0147507f1c30f15d7b2f021d57b9d89c81a4b5889689e91826 | 251 actual headers, latest conditional suffix |
| fixed-pair.bin | 1210 | 97569f412225ac41c1a38108d6cb1fbfa13bcac943887f3ed5f59ecb8f7ae62e | actual two-header predecessor relation and fixed proofs |

The full actual 251-row fixture remains explicitly metadata-only: no duplication of 251 PoW measurements. Tested actual fixed-proof rebinds on one and two canonical headers. The latest full partial checkpoint preserves 163 conditional links, 6 observed DAA and 2 PMT samples, and its unknown history anchors; it does not grant current bits or PMT validation.

Run generate.py and run_tests.py with the verified Blood 0.0.22 binary, vm or native. Source-only staging deduplicates byte-identical copies and changes only temporary manifests. Native uses LLVM/clang 19. Native-only cases cover the full actual projection, fixed-proof pair, and actual full pinned MLS genesis comparison bridge. VM uses smaller actual fixtures and all mutation/control cases. No nonce searches, mining, live networking, signing, private keys, funds, publication or older source changes.

Final verification: check passed; lint zero findings; VM 7/7; native 10/10. All five persisted binary fixtures, generated Blood test files and source receipt regenerate byte-for-byte.

Authority hardening follow-up: Blood bare function names are externally callable unless explicitly private. All production internal helpers are now explicitly private; no public functional API or canonical fixture bytes changed. The privacy test lane verifies direct external access to internal helper(s) and opaque capability construction is refused (for modules that expose an opaque capability). Reproduce with run_tests.py and privacy.
