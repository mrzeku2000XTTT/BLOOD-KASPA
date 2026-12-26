# Single-stream original archived IBD and state recovery

**Original Custom450 skip-PoW archive only. Not current Testnet-10
synchronization or current network admission.**

Extends the exact frozen `archive-pruning-ibd-end-to-end` native
consumer. Instead of separately supplied previous captures, accepts
one externally observed immutable **456-event** archive P2P transcript.
The observed run must be a single actual isolated native bidirectional
h2c stream; independent actual transport and verification package
`archive-complete-ibd-loopback` records that evidence. This native
archival state consumer replays it **offline**, without connecting
to public peers.

The `KBAWHO01` file has 8-byte magic, LE u32 event count, then for
each event exactly a direction byte (0 sent, 1 received), LE u32 raw
length and raw envelope. The whole observation is pinned independently
as one immutable sequence. The first 317 actual events are the original
proof/trusted/UTXO phases; the final 139 actual events are the original
ordinary archived IBD. Native code derives the exact previous three
durable proof-stage objects and ordinary transcript directly from the
same whole raw stream, verifying every previous canonical stage/transcript
SHA (no generated, substituted or independently replaceable positive
ordinary-body capture). The observed sent trusted request is retained
as raw evidence, not synthesized.

In addition to the prior exact 7 trusted canonical block-body witnesses,
77 trusted metadata rows, 198 complete received original typed UTXO
records and 115 ordinary received body responses, the extension stages
`archive-retained-ghostdag-context/ghostdag.blood` byte-exact. It checks
the actual five received field41 header raw frames from this whole stream:

- Minimal retained proof reconstructs selected parent/GHOSTDAG,
  higher-parent and DAA for all109 new header contexts, while
  **zero** new PMT contexts qualify; first numeric blocker row211,
  no consensus status issued.
- Explicit genuine original archived supplement134 reconstructs all109
  exact GHOSTDAG/higher-parent/DAA and PMT contexts. This is archived
  reference history, not evidence that the minimal remote proof is
  sufficient on its own or that a current node can admit the block.
- The complete opaque receipt additionally binds both exact digests,
  actual header subset, whole wire pin, and earlier full body/state
  receipt. It requires actual source and both completed durable proof
  and state gates before returning an archival state status.

The two existing durable single-writer stores remain separate and are
ordered, not atomically switched together. The proof store must be
verified complete before the archival state can be seeded; then
the existing 16-shard historical checkpoint/WAL can advance
row206's 198 UTXOs to the exact 422 UTXO root at row320, or inverse.
Cold startup checks the whole observation and both current pointers
again. Source, received transcript and original state commitments are
immutable. No current-state write or adoption path exists.

## Reproduce

Pinned Blood 0.0.22 and verified native Clang/LLVM19:

```sh
ACTUAL_COMPLETE_IBD_RECEIPT=/path/to/ACTUAL-COMPLETE-IBD.json ./test.sh
```

The independent recovery oracle packs only the actual observed raw
capture and validates all456 events against the prior independent
original fixture plan and prior independently observed complete
substream receipts. Reproduces exact source/plan and local complement;
regenerated producer bytes are discarded before positive replay.
Compiler checks/lint/VM/native tests, external privacy probes, and
supervised actual cross-store process death/recovery are executed by
the separate recovery oracle/harness. Optional `KEEP_WORKSPACE=1`
or `OUTPUT_RECEIPT=/path/to/verification.json` retains private evidence.

Normal isolated archival CLI:
```text
archive-single-stream MODE PROOF_PREFIX STATE_PREFIX SOURCE PLAN LOCAL WHOLE WHOLE_SHA --archive-skip-pow-only
MODE = run | status-low | status-high | inverse | status-inverse
```

`run` resumes the exact previous proof stages and state plan, without
independently supplied stage files or ordinary transcript. A repeated
same completed state is idempotent; stale plans refuse.

Two **explicit supervised laboratory-only** modes are also present:
`stop-after-proof` emits the verified full receipt with
`barrier:"proof-complete-before-state"`, `state:null` and waits
for stdin with no state pointer. `stop-after-low` emits
`barrier:"low-state-before-advance"` with the exact verified
row206 revision0 and waits. They do no additional writes on stdin return.
The parent harness verifies exact disk bytes, kills only its own isolated
native subprocess at the bounded safe barrier and cold restarts. These
are ordered cross-store recovery checks, not proof of atomic two-store
publication, actual hardware power loss, or interruption during a
pointer write.
