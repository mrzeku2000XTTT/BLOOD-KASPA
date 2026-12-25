# Scoped KIP-21 covenant opcode context parity

Read-only, native Blood implementation of the missing `OpChainblockSeqCommit` (0xd4) context boundary from the pinned stable Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04). The existing general and covenant VM packages previously fail closed on this opcode because there is no independently authenticated current selected-chain accessor. This component **does not** replace those executors or offer current admission: it demonstrates the precise opcode/accessor behavior on an immutable original public archive and a separate published mock script vector.

## Rules

* The actual Rust validator supplies the **selected parent**, not the spending block's own hash, as POV. The actual sequence accessor first checks selected-chain ancestry, then loads the referenced header's accepted-id-merkle-root and checks the strict threshold `low_blue_score.saturating_add(finality_depth) > high_blue_score`. Equality fails, including at saturation. This is intentionally not the inclusive SMT active-lane cutoff.
* The actual D4 checks accessor presence before attempting to pop a hash. A missing/pruned ancestor, known non-selected block and selected but unavailable/too-deep header have distinct refusal branches in the reference. A missing row in our bounded archive does not establish real pruning, so it returns `Unavailable`, not a fabricated real pruned verdict. Stack top is exactly 32 bytes; on success replace it with the actual 32-byte sequence root and account 32 additional script units, no signature operation.
* A nonconditional opcode increments the opcode count even if inactive. Inactive D4 does not access the stack or accessor. The outer 1,000,000-operation check is preserved. The standalone step checks conservative stack resource bounds and supplied already-consumed/allowed units; this is not a complete resource meter or proof that a complete script succeeded.
* Current input inspection recomputes the actual candidate header, body commitment/structural checks, transaction ID and full hash via the prior native roster. It derives exact ordinal/input-index previous-output references and the per-input committed units from the actual transaction tags. Legacy v0 uses 100,000 script units per sigop; v1 ComputeBudget uses 10,000 per unit; free allowance 9,999 for each input. Wrong version/tag combinations are refused. This is a **candidate-content diagnostic only**: actual spent-output script, covenant membership, GHOSTDAG selected parent and current sequence commitment context remain unauthenticated; there is deliberately no current opcode execution/lane or spend authorization.

## Source and evidence

`verify.py` verifies ten exact original Rust source files and the pinned stable commit using local Git objects and compares the same checkout bytes, then independently compiles the real D4 opcode body, both actual accessor query functions, strict threshold function, outer execute_opcode function, resource meter charge/consume methods, free units and ComputeCommit allowance. The typed harness models in-memory preordered/pruned header-store results and exact public mock hash stack representation; not a complete Rust node or actual network consensus test. It checks 207 outputs (105 strict/saturating threshold, 15 budget and 87 opcode/status/meter cases). The actual upstream published script vector expects the literal mock input block's output-root hash followed by EQUAL; its exact bytes are verified separately from actual archive material.

Original Custom450 Devnet skip-PoW archive SHA-256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`; all 692 original canonical header identities independently hash-checked in Python. Independent selected-parent max-work/tie calculation agrees with first parent on every path step. The exact 71 descending selected headers start at row 688 (actual child691 selected parent), ending at original row487. Four genuine sibling/future headers are separately known non-selected. Complete source roster sealed by SHA-256 `1b7600763ee853b3762ad4bbb7eba2ce541db413b79dae72f2cab7de87b81717`; finality **200** from this archive, never current TN10 432,000. The previous sequence-context verification independently established these actual original archive sequence commitments. Here the exact pinned bytes plus hash/first-parent joins are replayed; not proof that the current Kaspa chain accepted these blocks.

* Actual selected POV row 688 blue687: sequence `55e84c3e871ff346b8172cdcc71db556e1f0951e7842ce93add08d8dfb0b8ca1`.
* Actual selected row 488 blue488, depth199: `592d32933bc1ae90e1d3b61b32907c585789e2a39b99a7fb56ef647938d3cfa8`; within threshold.
* Actual selected row 487 blue484, depth203: too deep.
* Actual row 690 is not on selected chain, even though its score is close.
* Native Blood query/step tests compare 75 exact source statuses/root bytes, test budget, wrong hash lengths, absent accessor, invalid/altered archive source and unknown out-of-roster hash. No claim that any actual archived spent output executes D4. The public mock script is only a test fixture.
* Genuine recorded current TN10 candidate `8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860`: ordinary transaction inputs 1:0, 1:7, 6:7 checked against the actual seven-transaction body and exact 48-input roster. They use legacy v0, one sigop and 109,999 allowed script units. No v1 covenant-bearing current source-positive spend or accepted spent output is fabricated. The earlier bounded transport/body codec rejects covenant-bearing output preimages; extending full v1 wire and trusted state remains separate work.

## Reproduction

With pinned Blood0.0.22 and Rust1.95.0 on PATH, run:

```sh
python blood-port/next-tn10-covenant-context-parity/verify.py --upstream /path/to/pinned/kaspa-v2.3.0 --native
```

Verifier stages only exact prior source dependencies and private test fixtures in a scratch workspace, with no network/signing/mining/funds or actual consensus/storage writes. Current authority remains false for every success or refusal. See VERIFICATION.txt. No complete general script interpreter or consensus feature certification claimed.
