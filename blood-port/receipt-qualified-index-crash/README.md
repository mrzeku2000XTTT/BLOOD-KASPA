# Qualified archival index: real process-kill recovery

This extension reuses the **existing** receipt-qualified archive index, active selected-tip/path marker, original UTXO checkpoint, validated batch write-ahead log and sealed original row-222 acceptance proof. It does not add another database or authorize a current chain. The immutable KBAIDX02 scope and existing checkpoint/WAL layout stay unchanged.

## Owner change

`owner-reconcile.blood.fragment` adds one method to that existing scope's active owner: explicitly discard a possible incomplete tail only after the caller independently reconciles the same original request and sealed plan. It validates the exact catalogue, distinct paths, diagnostic before-image, old row/revision/root, replay state, and the **nonempty strict prefix** of the actual planned physical frame. Foreign bytes, zero-padding, complete, ambiguous or diverged generations refuse. It uses the existing journal state's explicit discard method, and compares the clean before-image byte-for-byte afterward. This is not evidence that two intents cannot begin with the same prefix; the caller must supply the independently reconciled intent and invoke discard explicitly. Ordinary commit never silently truncates a tail. Single private writer/immutable catalogue contract is unchanged.

The separate lab-only barrier file is staged into the existing journal disk I/O routines for controlled fault injection. No barrier, driver, extra capability, or test fixture rename is added by `stage.py --owner-only`. The staged lab barriers run strictly after actual stable I/O has returned, then block until an external harness kills that one child. They are not shipped runtime behavior.

## Tested historical transitions and crash boundaries

- Actual Custom450 selected row 220 (217 outputs) → row 222 (224 outputs) modifies 5 removed and 12 added UTXOs, plus selected-chain metadata. Kill after two stable physical sectors of the first append, while the WAL is 1,024 bytes. Fresh process refuses active admission/implicit append while the tail is incomplete, refuses a wrong-plan discard, and verifies unchanged files. Explicitly reconciles the exact prefix, discards the unfinished intent through the existing owner, commits and retries cleanly.
- Actual sibling row 222 → row 221 has **equal** UTXO root and sequence but a different selected tip/path. Native second append changes three metadata values/keys on each side and no UTXOs. Kill after its entire stable 47,528-byte physical frame before commit acknowledgment. Fresh process recovers original row 221 revision 2; retry does not append a duplicate; stale same-root row-222 plan and completed-tail discard refuse unchanged.
- Kill after durable row-221 checkpoint replacement but before old WAL rotation. Fresh process recognizes its exact after-image in the obsolete 98,608-byte WAL, safely retries and rotates to its original 24-byte anchor. Another fresh process confirms exact clean row-221 image without writes.
- One private copy receives a different physical nibble in the incomplete WAL. Explicit candidate-tail discard and retry refuse, with all copied files unchanged. The original catalogue's bytes survive every test unchanged.

The host verifier independently checks hash-pinned source-derived checkpoint image digests, all physical WAL nibbles and CRCs, exact revision links, complete remove/add sets derived independently from each actual before/after image, full application of each delta, and exact checkpoint bytes after physical rollover. It does not accept selected-tip equality solely from UTXO commitment equality. The archive's exact state root is `c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59`; final original after-image SHA256 `1e6b95a3905e8e489dfd3d9e2887548ab4481e2b68de8c4536a77aea070d983e`; final WAL SHA256 `e19c714be18b9a6a3cbc0daeda7f7ef02e48c772614fb3dd29cfb47790626640`.

Seven actual native subprocesses including **three SIGKILLs**. These are process deaths between completed stable I/O operations, **not** hardware power-loss, partial-device-write, multiwriter, full active forward/reverse-map, unbounded storage or live consensus claims. All files in a fresh private directory; network namespace distinct; no live database, peer, signing, key, wallet, funds or authority involved. See `VERIFICATION.json` for exact results and staged source pins.

## Reproduce

Verified Blood 0.0.22 + staged Clang/LLVM19, official Rust source checkout pinned at `2607c4629fe3eddad4e957247c6955358fc96e04`. The verifier invokes the pinned prior package's independent original-data oracle, stages the exact existing owners, checks and tests owner-only sources, builds the private native fault-injection lab in a separate stage, then runs its process tests under a new user/net/PID namespace. One development build reported an inherited optimizer loop-unroll warning; the final fresh build passed and owner lint is zero.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
  --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
  --receipt /path/to/new-private-receipt.json
```

Optional `--accepted`, `--join`, `--partition`, and `--prior` override the exact earlier package directories if verifying before publication. No dependencies or binary are fetched; no live files are read or modified.
