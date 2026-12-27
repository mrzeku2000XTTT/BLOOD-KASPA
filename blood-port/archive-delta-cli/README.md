# Cold native archival selected-chain transition CLI

A read-only product entry point over the previously verified typed
`archive-full-selected-chain-map`, `archive-joint-chain-reader` and
`archive-chain-reconcile` storage implementations. No duplicate
writer or storage/journal, no RPC listener or Grok's handler work,
no new current admission. Uses original Custom450 Devnet **skip-PoW**
archive only. Rust remains the independent reference, not an engine.

## Native command

    archive-delta /private/original-source.bin /private/store/arch /private/queries.txt

The first file is the exact 5,334,102-byte prior native original archival
corpus fixture SHA-256
`f7c5bebea0f82986bab2c0e58d370504abcb11e490e93aeed5bd263d25973b73`.
Second is the private filesystem prefix of the actual previously
committed joint archive store (not a real/current node directory).
Third is a bounded request file. The native program reconstructs and
validates the actual 5,000-row original proof, retaining at most ten
requested historical row checkpoints. With that sealed proof it cold
opens actual full typed historical and active generation readers, and
uses the actual previous generation-lineage and selected-delta API.
No raw receipt can substitute for the proof. The prior fixture oracle
is removed from the CLI workspace and dependency; it is used solely
by the external independent test verifier.

One strict ASCII request per line, single spaces, final LF required:

    archive-delta <fromRow> <fromGeneration> <toRow> <toGeneration> <R|A> <limit> <cursor>

- Rows are canonical decimal source archive rows321…5000, not selected
  index or DAA height; both generation digests are nonzero lowercase
  64-digit hex, required for every query.
- R = removal order (reverse old selected tip to common child),
  A = addition order (ascending common child to new selected tip).
- Limit 1…128, use `-` for first page. Subsequent pages use the returned
  nextCursor, with identical request binding. At most 64 requests per
  file, each ≤512 bytes, at most ten distinct retained rows.
- Fixture sample of old 692 generation to archived latest 802, page 8:

    archive-delta 692 6343af0a5dc9abac67415cf7c6f95bcbfd126929f181d25cf1cca9ebed196615 802 0b88c125d9e407c28ebcbbfc88aa14ffd0663141fc70746b3631d26127a72d57 A 8 -

Each line yields one JSON reply with request ordinal, exact from/to
source rows and generation digests, common selected index and block ID,
total removed and added counts, direction, offset, limit, ordered
`entries:[{height,id}]`, nextCursor or null, archiveOnly true and
currentAdmission false. Typed refusal emits request ordinal,
error category, archiveOnly true and currentAdmission false. Invalid
request grammar/current commands are refused; bad outer file bounds,
wrong input archive source, or invalid retained set produce nonzero
exit status before normal replies.

There is no production current-network readiness inference. A repeated
archival selected tip or equal UTXO root is not the same generation.
Each query requires the exact expected active marker at opening and
before/after physical page reads. The historical endpoint must be an
ancestor of that exact active marker through the validated immutable
joint+paired-state lineage. The CLI neither selects nor activates a
marker. Physical path data and returned reciprocal lookups use the
previous sealed reader unchanged.

## Cursor contract

Deterministic **131-byte** token encoded as 262 lowercase hex characters:

- magic KBCDEL01 (8 bytes)
- old source row LE u64, new source row LE u64
- old and new generation digests (32 bytes each)
- direction: 1 removal, 0 addition (u8)
- exact page limit LE u16, next offset LE u64
- SHA-256 of preceding 99 bytes.

Parser rejects changed scope, direction, limit or malformed token before
reading a page. This digest is a public consistency checksum, **not a
MAC, a secret, an authenticating proof, or a permission token**. Anyone
can compute a well-shaped cursor; an exact typed archive proof and
current active *archive* marker are still required and each offset is
bounded by the checked physical result. Never trust a supplied cursor as
a synchronization or spending authorization. An explicitly requested
terminal offset returns an empty page with no next cursor.

## Reproduce

Requires verified Blood0.0.22, native LLVM19/Clang19, Python3 and Linux
user/network/PID namespaces. Stage verifies frozen exact prior source
package including its manifest SHA and 129 staged Blood source hashes.
Materializes on a separate private copy, never upstream checkout.
Runs pure cursor/grammar checks in VM and native release. Native CLI
tests use independently calculated original path records, generation
hashes and cursor bytes, against three independent cold native processes.
They consume read-only private copies of the 252-file *actual prior*
six-generation store, a prior genuine committed same-root sibling
marker in a separate archived view, or an intentionally corrupted
intermediate manifest on a private test copy. No active pointer write
occurs in the CLI. All copied files and original store hashes checked
unchanged. The original unmodified store must match every independently
expected physical object before testing. If no authorized previous
actual native run is provided, the verifier builds/runs that source-only
typed predecessor lab first.

    BLOOD=/verified/blood ./verify.sh /path/to/BLOOD-KASPA/blood-port /path/to/previous-typed-reconciler /private/new/scratch [previous-actual-runtime-dir]

The test proof uses original source, not fetched live peers or current
state. No signing, keys, funds, mining, public network or notifications.
No binaries, raw captures, archive databases, or generated fixture files
included here. No concurrent writer or adversarial filesystem security
claim; previous archive read/write contracts require private stable
paths and a serialized environment. The original proof reconstruction
cost on process startup is significant; this is an offline batch CLI,
not a scalable network-serving endpoint.

## Verified result

Native actual run: 3 cold processes each reconstructed the complete
5,000-row original history from the supplied original fixture. **51**
exact independently checked JSON replies (37 successes and 14
intentional typed/protocol refusals), 210 returned selected entries,
and seven additional native CLI preflight refusals. All 252 original
physical files and each of the three exact 252-file read-only copies
were preserved byte-for-byte; no added file names.
Same-root actual 692→691 reorg returned the original row692 tip
removal and original row691 tip addition at the same selected index233.
A later immutable same-tip generation was refused when not active.
Old-generation to final pages agreed with every independent cursor
token; a token bound to old rev0 was refused for repeated old tip rev4.
An intermediate corrupted immutable marker was rejected, while a
later unaffected legitimately committed ancestry interval returned its
independent expected page. Current-only malformed requests can return
their refusal without loading any source archive.
Both pure tests passed VM and native-release, compiler check and zero
lint findings. Deterministic restage reproduced all 129 staged source
hashes exactly. Sanitized exact request and response SHA receipts in
VERIFICATION.json.
