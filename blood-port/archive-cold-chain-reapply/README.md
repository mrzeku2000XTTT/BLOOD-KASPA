# Cold archival canonical branch cycle

Small overlay of the exact previously qualified `archive-cold-sibling-rollback` owner. It implements the original `DagTraversalManager::calculate_chain_path` ordering over the pinned, authenticated selected-parent context, reporting removed rows tip-first and additions common-ancestor-first (excluding the common ancestor), including an explicit truncation diagnostic for the original optional addition limit. The independent Python oracle rehashes all 662 public archival headers and derives actual selected-parent ancestry from full blue work and raw-header hash. Original method source is pinned to Rust commit `2607c4629fe3eddad4e957247c6955358fc96e04`, SHA-256 `f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae`.

Actual verified paths:

| From→to | Common | Removed | Added |
|--|--|--|--|
| 660→657 | 657 | 660 | none |
| 657→660 | 657 | none | 660 |
| 660→661 | 657 | 660 | 661 (geometry only; never writable) |
| 660→660 | 660 | none | none |
| 651→660 | 651 | none | 655,657,660 |

The noncanonical sibling's equal state/sequence commitment does not convey a write permit. `ColdChainCycle` combines a sealed prior sibling choice, authenticated current archive source, exact canonical writer permit and fully computed untruncated paths. It delegates the actual durable writes to the existing forward and rollback owners; no new physical writer, storage protocol or general authority. Each explicit action requires the exact intended block identity, refuses noncanonical sibling, verifies existing file bytes, and is independently idempotent. It cannot initialize a missing or overwrite an unrecognized/corrupt file. The original geometry method is diagnostic only.

Reproduction: `verify.py --prior <completed archive-cold-sibling-rollback test-run> --work <new scratch directory> --source <pinned BLOOD-KASPA public source> --rust <pinned Rust reference> --blood <Blood 0.0.22> --receipt <receipt.json>`. Exact prior source ledger SHA-256 `3f270036579a8f04eadc2842484ee650da2adb3ce6d965acdb81d59fce9477af`. Compiler/tests execute offline in isolated user/net/pid namespace. No staged prior live images or prior compiler database is copied. The existing native writer reconstructs exact sealed archived images from source. Four native test groups passed (existing sealed writer; actual rewind; independent fresh process cold reapply; independent fresh process final reopen), check, lint 0. The actual candidate image cycles 660→657→660 in scratch, verifies idempotent retry of each durable generation, exactly restores the 116,498-byte 1,096-UTXO original ancestor before native restart, then the exact 118,418-byte 1,102-UTXO canonical image. Final cold read verifies all 20 original physical keys and absence of all 10 sibling-version keys. Original reference images remain unchanged. The two replay images' exact SHA-256s are in the executed receipt.

This is a bounded historical single-writer rollback/reapply, not a live sibling reorg, general virtual acceptance algorithm, newly demonstrated mid-write crash, production database equivalence or current-network authority. No public peers, real funds, keys or live state. Native filesystem integration is tested; no new VM run or original Rust binary execution is claimed in this small overlay. Previous sealed-source proof tests remain the prerequisite.
