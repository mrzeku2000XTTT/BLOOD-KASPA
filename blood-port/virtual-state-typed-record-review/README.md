# Source-derived bounded typed VirtualState row codec and read-only owner review

Independent Blood codec for **complete bounded original field framing**
of legacy/current VirtualState records, plus exact physical-key dispatch
and read-only projection through the existing singleton owner. It is
not the original synthetic aa/bb owner codec: actual typed UTXO records,
original field order, vector/map/framing, wide words and sequence
commitments are parsed. **No real serde/bincode crate execution or
production/current state admission is claimed.** The pinned library
dependencies were unavailable in this offline environment. Do not
treat this as validated general VirtualState production bincode parity,
consensus, actual Ghostdag/DAA/MuHash/covenant validation, LKG activation
or a live state migration tool.

## Original source and measured independent boundary

Pinned Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04
source paths/digests in RUST-SHA256.txt. The independent reference
checks original ten-field VirtualState/PreToccataVirtualState order,
GhostdagData, MuHash members and U3072→Uint3072 serialization, Uint192
three LE u64 limbs, Uint3072 48 LE u64 limbs, fixed Hash binary tuples,
KType u16, BlockRewardData and ScriptPublicKey binary struct fields.
Checks Cargo.lock bincode 1.3.3 and serde 1.0.228. Original crates
not fetched or compiled. Rust1.85.1 compiles exact extracted struct
declarations (serde derives removed in the adapter), exact unchanged
SeqCommit::from_legacy_digests, serialize and deserialize method bodies
against documented binary sequence/visitor adapter, and exact unchanged
From<PreToccataVirtualState> for VirtualState with an adapter for the
already verified previous UTXO diff vector conversion. Independent
manual Rust field-framing adapter agrees byte-for-byte with Python
independent documented fixed-int little-endian encodings. Actual
source-derived fields, not the actual serde derive/bincode implementation.
Independent sequence visitor controls accept zero/one and refuse two
current digests. This explicit boundary is required because real
full-library execution remains a future parity gate.

Five complete source-derived typed row fixtures combine original
legacy/current regression outer-state shapes with earlier pinned
original UTXO diff fixture bytes, plus non-default ordered
Ghostdag vectors/maps, wide blue work, both MuHash limbs, rewards
including maximum numeric values, scripts, and non-DAA set.
Original regression outer shape uses parent 77…, daa999, bits
1f00ffff, time1700000000, default Ghostdag and numerator/denominator 1;
embedded previously validated actual old UTXO-diff byte vector is
not claimed to be a raw original full VirtualState DB dump.
Current reward fixture, legacy empty/multiple digests and current
empty SeqCommit tested. Five independent full record bytes and
projected-current bytes agree exactly; REFERENCE-RECEIPT contains
source pins and all public fixture bytes. No current authority.

## Bounded typed field codec

- Physical key exactly 1c (legacy) or 1c01 (post-Toccata current) from
  previous actual singleton key constructor. Unknown suffix refuses;
  no heuristic layout detection.
- Ordered parents vector; Ghostdag score, raw 24-byte LE work,
  selected parent, blues/reds vectors, anticone hash/u16 map; daa
  score u64, bits u32, median u64; numerator and denominator raw LE
  384-byte words each. These are serialization values, not verified
  proof-of-work/consensus or finalized MuHash commitment.
- Actual previous UTXO-diff-value parser receives explicit legacy
  or current mode. A tiny stage-only added prefix entrypoint uses
  its exact existing bounded parse_side/entry routines and captures
  consumed bytes; previous standalone exact-end decode unchanged.
  Uses actual typed entry conversion/default None covenant for legacy
  and prior ordered encoder; no fake opaque diff-length assumption.
- Legacy vector of digest Hash32: original From conversion preserves
  exactly one, otherwise zero. Current SeqCommit accepts length zero
  (zero hash) or one; length two or more refuses. Current serialization
  emits one hash always, including zero. Subsequent reward map
  (hash/subsidy u64/fees u64/ScriptPublicKey version u16 + byte vector)
  and non-DAA hash set parsed before exact input consumption.
- Max complete record 65,596 bytes (existing bounded singleton storage
  value limit), at most 64 per outer list/map/set, prior diff side
  and script bounds. Reject duplicate map/set keys (stricter corruption
  behavior than relying on original HashMap invariants), unknown layout,
  impossible width, truncated fields and trailing bytes. Preserve
  supplied map iteration order for ordered projection; original
  HashMap order is not canonical. No assertion this encoding always
  matches arbitrary Rust map iteration order or all unbounded cases.

## Existing owner integration, read-only

Uses previous exact retained singleton journal owner and replays
complete physical history, checking independently expected active and
historical generation pins. Constructs actual typed decoder results
from recovered legacy/current raw records, feeds exact canonical
current projection into previous singleton_item.read_plan and reports
the original selected layout and proposed ordered put/delete/cache
steps. Present live wins (even corrupt live, no fallback), missing
item, legacy eager migration and live no-write policy unchanged.
No projected write is executed. Cold review double-checks retained
history/generation via previous actual owner guards; no synthetic
aa/bb codec used to establish typed review result.

New binary deliberately only accepts read-only inspect or
typed-owner-review routes, never seed/apply/reconcile/activation.
Prior synthetic seed binary is used **only** in external private test
harness to create exact physical fixture checkpoint/WAL pairs. All
actual query paths remain nofollow read-only. CurrentAdmission false.

    virtual-review inspect 1c /private/legacy-record.bin
    virtual-review inspect 1c01 /private/current-record.bin
    virtual-review typed-owner-review /private/singleton-history-lab-typed ACTIVE_PIN REVISION HISTORICAL_PIN

Inspect emits exact raw SHA, projected current row SHA/length and
typed field metadata. Owner review emits exact active/history pins,
selected decode origin, physical probe order, failure category and
proposed steps (key and value digest), typed field summary. No raw
owner file changes and no authority from a report or a hash.

## Measured verification

9 VM and 9 native release tests (2 inherited synthetic-owner tests,
7 typed record/control tests), check/lint zero. Actual original
SeqCommit custom methods and PreToccata conversion compile in the
documented adapter; five whole typed record vectors compared exact
byte-for-byte to Blood decode/project, including full input end
consumption and strict negatives. 63 native program invocations:
55 read-only calls (43 intentional refusal exits) and eight previous
synthetic seed setup invocations. Five direct typed inspect success,
seven typed cold owner review success (including typed diagnostic
failure for corrupt/missing row). Legacy proposed current-put/delete
legacy, empty/multi collapse, live precedence, corrupt live never
falls back. Invalid physical key, truncated/trailing records,
duplicate map, invalid current multi, nofollow source symlink,
stale/missing generation, corrupt complete WAL and attempted mutation
command refuse. All actual physical checkpoint/WAL bytes in every
queried store unchanged. No user/live data. One positive external
typed review API, two private-field compile denials. 31 exact staged
Blood sources. No large raw archive replay.

    BLOOD=/verified/blood RUSTC=/local/rustc ./verify.sh BLOOD_PORT PRIOR_SINGLETON_HISTORY RUST_REFERENCE NEW_SCRATCH [PREVIOUS_SYNTHETIC_SEED_BINARY]

Linux offline local Blood0.0.22, Rust1.85.1, native LLVM/Clang19,
Python3, isolated network/PID namespaces. If seed binary omitted,
rebuild exact previous frozen source stage. All fixtures private and
synthetic or previous original public value vectors. No GitHub
mutations, real-state writes or external networking.
