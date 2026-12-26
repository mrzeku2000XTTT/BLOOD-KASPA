# Durable original archive-only pruning lineage

Bounded metadata-only durability for the earlier verified p402→p602 transition. This is an **archival selection/report, never a consensus processing/pruning pointer**. No UTXO/SMT writer, state/joint-store mutation, live header/body status, current activation, network or additional complete archival body replay. Single-writer archival evidence, not a production database.

## Canonical receipts: no persisted trust flags

The independent generator uses the frozen original transition fixture and exact prior source input pins. There are exactly three lineage files, with stable publication and exact reread:

- Immutable `-base.bin` (784B), revision0 p402, SHA-256 `60b8d6be8d2d353cf4254aa3332754250eaab57efb5884a69da890880932a2c6`.
- Immutable `-next.bin` (792B), revision1 p602, SHA-256 `c4df9849ef12837e78259ba953d120048ab0221dc4b390493bbf8fbf2b8a9f0e`.
- Stable `-head.bin` (144B), canonical `KBLHEAD1` numeric revision, selected immutable generation hash, previous marker hash, head seal and SHA-256 checksum. Independently expected old marker `e47455205b5c3342a3be3116aab115da483cca148caff64c259a65fd64eee117`, next marker `e690c082ec142921714fcc7026ae698d4a2b1214324bfdf7d842528459b18def`.

The immutable records encode original source and authority pins, all input evidence pins, previous generation/head seals, actual point/relay coordinates, root-bound UTXO/SMT/sequence/proof digests, history and work/finality coordinates. No serialized `trusted`, `accepted`, adoption or status booleans. A checksum alone is not authority: caller supplies independently expected exact marker pin. Exact-old-marker rollback against expected next pin refuses. Without that external expected pin, an old genuine selection cannot be distinguished from replay of its exact old file; the API does not make that inference.

## Cold reauthentication and recovery

`kaspa.archive_pruning_lineage.bind` accepts only exact independently pinned original source bytes and reissues the 1,200-header authority and p402 root-bound snapshot predecessor using the prior frozen transition. `reopen(prefix,anchor,independent_expected_marker)` checks actual marker and all immutable lineage bytes. At revision1 the actual prior p602 263-event captured local stream is reconsumed through the real prior native verifier, and the original predecessor/work/history transition is rederived. Every receipt byte must equal newly verified output; marker reread before issuing active archival view. The report interpretation is not read from trust flags.

`initialize` publishes exact base and base marker. `stage_next` rederives complete next point, stably writes/rereads immutable successor but retains base marker; returns digest only, not Head. `advance`/`recover_next` require exact still-current base marker, rederive complete original evidence, verify both generations and use the existing Blood `Fs.write_durable(..., Stable)` primitive for the small selected-lineage marker. Divergent existing generation refuses; missing marker with surviving successor refuses initialization instead of guessing rollback. Bounded regular-file no-follow reads. `reopen_generation` is read-only only for generations on selected lineage; staged orphan is neither active nor historical. `active_head` returns the previous sealed archival Head only for active archival view; historical view refuses. `request_current_activation` always refuses. No durable chain state writer.

The native CLI has no socket capabilities. Each cold process reads and binds exact original source inputs again. `hold-stage` and `hold-commit` are explicit lab barriers after stable file publication; harness holds stdin and sends actual SIGKILL. Stable filesystem API and actual process interruption are tested, not physical power-loss or concurrent multi-writer guarantees.

## Actual native verification

34 distinct subprocess cases: nine positive cold lifecycle operations, 23 intended refusal cases and two actual SIGKILLs. Kill after durable immutable p602 staging but before marker selection: fresh restart reauthenticates p402, refuses treating orphan as active or historical, then cold exact recovery reissues p602 transition and selects next. Kill after stable marker selection: fresh restart reauthenticates p602. Stale advance/recover/init, unknown expected pin, exact old marker rollback, tampered checksum and correctly rechecksummed forgery, tampered/truncated/missing immutable generation, lost marker with surviving successor, symlink no-follow, divergent orphan, and altered/missing source evidence all refuse unchanged. Historical views do not yield active head. This is archival evidence only, not live Kaspa adoption.

## Reproduction

Use original verified Blood0.0.22, compatible Clang19, local protoc, workspace TMPDIR. Source-only shipment; no binary or runtime state. On clean checkpoint-only source checkout, restore earlier source receipt via exact previous materializer.

```sh
python ../archive-continuous-pruning-full/materialize.py
python generate.py --emit /scratch/pruning-lineage-inputs
python verify.py --blood /verified/blood --receipt /scratch/pruning-lineage-verification.json
```

Optional `--transition-input /scratch/previous-exact-transition-inputs` reuses already generated exact original source inputs; `--multi-input` forwards to previous generator if needed. Both are SHA checked. Source and stage ledgers pin previous immutable verified transition and new source. External semantic compiler refusal probes prevent reading private Anchor candidate bytes or View marker and writing View active status. No persisted field can authorize a live or current pruning point.
