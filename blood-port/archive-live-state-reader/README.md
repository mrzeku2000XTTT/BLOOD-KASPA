# Native read-only local archival query service

An additive typed reader and native local batch CLI over the actual previously **live-created same-native-process archival IBD state**, original Custom450 Devnet skip-PoW archive from pinned Rusty Kaspa v2.3.0. Blood0.0.22. This is **historical archive row320**, not a current UTXO or wallet balance API, actual current sync, mining/transactions, spendability, public network RPC listener, production DB or live state adoption. Every response explicitly reports archivalOnly=true, currentAdmissionAllowed=false, currentSpendabilityKnown=false.

## Actual native state binding and iterative index

- Stage exact previous archive-single-stream-ibd-state source and add only storage_reader.blood, reader_gate.blood, and separate query CLI. No old package changed.
- Native open independently rebinds the exact actual observed latest historical whole transcript, original source/plan/local complement, complete existing proof/trusted/UTXO/ordinary/GHOSTDAG gate, current active proof generation, and actual archived row320 state generation. Existing 16-shard WAL loader verifies every physical value, exact immutable manifests/objects and original MuHash. The new reader exposes only opaque verified read-only view; no arbitrary caller flag or cleartext snapshot grants authority.
- The typed IbdReader stores 16 per-shard immutable canonical physical outpoint-key arrays and 17 cumulative ordinal offsets over the already verified disk snapshot, not a second value table. Direct outpoint lookup computes the canonical compressed physical key and uses prior actual shard snapshot lookup. Page ordinal jumps via cumulative offsets; within a page walks only requested bounded key range, obtains each value from the actual verified native shard snapshot and decodes exact canonical typed records. No full scan on every page, no fabricated balances. Initial open remains full proof and full disk-state verification. Exact active proof/state generation pins required for each batch/page. Actual scope: 422 high archived records, 16 shards (prior underlying store bounded4096); not unbounded production DB.
- Typed interfaces in kaspa.archive_shards: open_ibd_reader(prefix,IbdRange,expected_generation), ibd_reader_status, ibd_reader_lookup(generation,id,index), ibd_reader_page(generation,offset,limit), ibd_reader_still_active; sealed IbdReader. In kaspa.archive_complete: open_archive_reader(prefix,Complete,expected_proof,expected_state), archive_reader_status/lookup/page/still_active; sealed ArchiveReader. The latter consumes only existing full actual-capture archive Complete. No writer issued via read-only view.
- CLI reads one bounded local query tape and emits JSON Lines. It verifies both pointer generations again before releasing any results; a later malformed/bounds-failed request returns no partial results. This is a serialized read-only snapshot, not a cross-store lock or concurrent writer guarantee. CLI has Fs/Env/Stdio only, no Net cap, no listener, no write call. The broader existing dependencies contain other legitimate writers; the reader entry does not invoke them, not a formal OS-wide read-only capability policy.

## Request tape format KBAQR001

8-byte magic, 32-byte exact expected proof generation, 32-byte exact expected state generation, LE u16 query count 1..32; each query:
- byte 1: status.
- byte 2: exact txid 32 bytes, LE u32 output index; missing outpoint returns entry:null, meaning absent from this historical snapshot only.
- byte 3: LE u32 ordinal offset, LE u16 page limit 1..128. nextOffset is null exactly at terminal end. Across one batch total requested page limit ≤1024 (input tape ≤2048 bytes).

Pages use canonical variable-width compressed outpoint byte-key order, not human numeric index order on equal txid. Results provide exact original transaction ID/index, integer amountSompi, script version/hex, DAA score, coinbase and covenant ID if present. Every result contains both generation pins, archive block identity/root/sequence, count and explicit archive-only/unavailable current-spendability flags.

The pure Python make_query.py is optional client-side request packing only; native proof, storage and query implementation are Blood. Example using verified actual archive proof/state pins:

    python make_query.py --proof-generation 0ed618585c7ea575034347c8fb74154d94bfd8d4958fe08e60f091da399aec1d \
      --state-generation 47d72db892206c7ed9bc18c1543fcd296582a346462f2883b4854ab0a5a0a29c \
      --status --lookup 019e58a71446e3a04c31e2756a938041c5728dc9de38630f10e260f9dffd8c92:0 --page 0:16 --out query.bin

Native command:

    archive-live-state-reader query PROOF_PREFIX STATE_PREFIX SOURCE PLAN LOCAL ACTUAL_WHOLE WHOLE_SHA QUERY_TAPE --archive-skip-pow-only

ACTUAL_WHOLE is exact KBAWHO01 packed from the actual complete same-native-process live capture after state creation; proved SHA52ccba6f950f16f8afd91b7a57f4d39faf1c4354e1c7f596b2355cf9a3350e3a. Do not provide generated substitute response bytes. The retained actual live-created files and typed actual provenance are prerequisites. See archive-live-state-cold-recovery verification and test runner.

## Actual verification

The independent harness repacks actual new live raw capture only, checks prior native live receipt and exact live-created/cold-verified bytes. Native query runs in a fresh isolated PID/network namespace, loopback only. Two cold identical query batches each return 14 results: one status, seven known/missing outpoints, four full pages reconstructing all422 original UTXOs plus terminal empty and actual shard-boundary page. Independently rebuild complete MuHash from returned rows; exact original 7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1. All fields/order equal independent original public accepted-past typed source. Actual JSON output deterministic SHA7fed82b2…, raw ordered row digest b56519f1…. Both original live-origin 43 files and valid copy unchanged.

17 fresh native subprocess checks, including wrong proof/state generation, invalid page after valid status (zero partial output), size/count/budget/truncation/trailing/unknown tag, changed actual whole/current flag, corrupt trusted stage, incomplete proof and corrupt physical shard. VM1/1 and native1/1 parser tests, check/lint0, external privacy4 incl same namespace private helper denial. No previous source edits.

Reproduce with exact Blood0.0.22 / Clang-LLVM19, verified retained live-created proof/state prefixes, and independent original source files:

    BLOOD=/path/to/blood WORKDIR=/private/work PROOF_PREFIX=/private/proof STATE_PREFIX=/private/state \
    SOURCE=/private/archive.bin PLAN=/private/plan.bin LOCAL=/private/local-complement.bin ./test.sh

Optional ACTUAL_LIVE_CAPTURE/ACTUAL_LIVE_RECEIPT may name identical validated actual files; required source dependency hashes are pinned. No network connect, state writer, wallet or current-authority operation.
