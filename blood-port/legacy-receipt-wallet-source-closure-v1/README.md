# Legacy receipt UTXO + SDK scan source-closure trace

**Read-only independent static provenance only.** No compiler, generator, materializer, binary download, fixture unpack, stage assembly, VM/native/CLI run, or new code. PR177 is draft at 358333f84f41491f5175060c371ad30ba1118e5f (86 files); scanner package manifest 33d3269e89329c89754456977260ff193341fa1f9affbfcf4eba008008110a1a.

## Actual stage closure

- Existing consumer stage starts from exact 181-path pre-consumer pin ledger. **151** direct public source copies, **14** exact historical script transformations, **5** exact manifest literals = **170/170** independently read/hash matched (source Git blob hashes recomputed too). Another **7/7** source owner file reconstructions match exact stage pins, from prior public entry/event/import diffs and extraction of the shared wire helpers. No substituted source.
- Four stage paths are generated: `query/full_fixture.blood`, `query/small_fixture.blood`, `wallet-cli/archive_fixture.blood`, `wallet-cli/current_fixture.blood`. Their exact expected hashes are in CLOSURE.json. Public generation scripts and all named key input metadata are present, including packed checksum manifests and chunk names/sizes. The four actual generated stage bytes are **not available or recreated now**. The full 188 stage is not qualified.
- Old consumer stage adds two exact public consumer files, exact final entry splice, and existing generated workspace manifest, yielding 184. The legacy receipt proposal adds two source files and modifies only entry (186); the scanner successor modifies two existing prospective files and adds two source/test files (188). Exact published source-ledger pins all retained. No new implementation or second staging driver in this report.

## Why the historical generation is not a lost codebase

The original wallet event integration uses git archive of BLOOD-KASPA e92799b88f240d2413a6d310ac3ae37d7d09b0a5 plus Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04 original wallet, txscript, consensus and integration data. For query fixtures the existing `tn10-node-checkpoint-query/generate.py` delegates to `tn10-node-evidence-coordinator/generate.py` using exact public header gzip + packed body/source receipt and existing relay witnesses. For the archive fixture `wallet-readonly-cli/generate.py` uses the exact public historical source receipt and native-full test source checkpoint. For current refusal fixture it derives the exact prior `tn10-native-node/generate.py` actual captured genesis and source/caller witness inputs. Seven relevant packed chunks have exact manifest pins and matching public tree sizes; no chunk bytes downloaded or unpacked. The six original SDK reference file hashes match; Rust original compressed archive metadata is present, bytes not fetched.

## Current execution blocker and supported future invocation

The current cloud environment has no on-PATH Blood, Clang/LLVM/lld or protoc. `vtkprotoc-pv5.13` exists but its identity/version was not executed or certified. The exact materialized generated four stage source files and the real cold source owners are not present in the project workspace; existing public original recipes and metadata identify them rather than requiring invention. Prior cold source ledger preserves 165 paths (138 archive, 27 isolated TN10). Need a separately authorized qualified isolated environment, actual Blood 0.0.22/compatible native toolchain, original Rust reference and verified protoc, and exact cold test-only owner fixtures. Do not build, reacquire/download or stage in an unqualified environment.

**Avoid old route:** `tn10-native-node/test.sh CHECK_ONLY=1` still invokes compiler check/lint, and `wallet-readonly-cli/test.sh` materializes public fixture data and executes the native node/provision tests. Those are not read-only closure checks. Current package verifier is a read-only exact stage checker only. Once a qualified isolated source stage already exists and all 188 hashes match, the actual existing consumer script's owner-only commands are:

```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=<qualified-private-path> BLOOD_PKG_CACHE=<qualified-private-cache>
cd <exact-188-path-source-stage>
"$BLOOD" --db "$QUERY_DB" check
"$BLOOD" --db "$QUERY_DB" lint wallet-cli
"$BLOOD" --db "$QUERY_DB" test wallet-cli --engine vm -k 'vm ' --timeout 180
"$BLOOD" --db "$QUERY_DB" test wallet-cli --engine native --release --timeout 180
"$BLOOD" --db "$QUERY_DB" build kaspa.wallet_cli.main --release -o <new-qualified-private-binary>
```

Set actual verified existing executable/database/path values, not these placeholders; use the exact prior original fixture owners and existing prior read-only verification/privacy controls. New scanner tests and real cold CLI checks need their own qualified invocation and fresh receipts; old tests are not evidence for new code.

## Genuine positive fixture remains HOLD

Exactly 6,816/6,820 original live-in-archive watched records at row4996/5000, absent watch 0. Existing complete legacy query cap 128 means the true populated watch must refuse, true absent watch can eventually pass genuine complete empty scan. No partial response, fake fixture, FullIndex V2 duplication, current/wallet authority or positive nonempty complete historical claim. Positive nonempty needs a genuine sealed supported original watch with 1..128 records.
