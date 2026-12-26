# Native archival mempool RPC: verified official verbose converter fields

The prior exact native recipient-to-read-only-RPC service projected structural RpcMempoolEntry without verbose data. This additive stage reuses the exact prior actual ingress, same PID read-only service, actual selected archive root/generation and sealed local candidate state, and **fills all mempool-specific verbose fields selected by the pinned Rust converter for these original v0 cases**. No current mempool, live spendability, public peer, forwarding, signing, private keys, mining, or admission.

## Pinned reference semantics

Pinned Rusty Kaspa v2.3.0:
- rpc/service/src/converter/consensus.rs get_mempool_entry, get_transaction, get_transaction_input, get_transaction_output. Exact get_transaction(..., header=None, include_verbose_data=true) means transaction ID and full witness hash, noncontextual compute mass, block hash as default zero hash (64 hex characters), zero block time (proto default omission). Do not substitute original archival block ID/time or infer confirmation.
- rpc/core/src/convert/tx.rs and rpc/core/src/model/tx.rs: input conversion sets verbose_data=None, so neither UTXO-entry verbose nor fake previous-output metadata is injected. The actual upstream get_mempool_entry does not include populated input UTXO metadata even for a fully populated ready entry.
- rpc/grpc/core/src/convert/{tx,mempool}.rs: exact proto field/string conversion including isOrphan and calculated fee default zero.
- consensus/core/src/mass/mod.rs: exact estimated serial-size formula, script size and sigop parameters. For actual original ready A/C/B compute 1,624, estimated size264, transient1,056, storage0. Original missing-input O has compute2,036, two outputs, storage4,722; no actual fee until populated. No normalized-feerate metric substituted for compute mass.
- **Correct network prefix:** testing/integration/src/consensus_integration_tests.rs json_test explicitly applies DEVNET_PARAMS.override_params and Config::new; actual archived override has no network override. consensus/core/src/config/params.rs Devnet, crypto/addresses/src/lib.rs prefix kaspadev, crypto/txscript/src/{script_class,standard}.rs exact class strings and script-key extraction. All four actual public original fixture outputs independently yield the previously pinned public kaspadev address. The native P2P transport lab's version name does not change this archive converter context.

One shared existing RpcTransaction writer now optionally emits converter verbose data (deterministic staging-only adaptation). Its public structural encoder still calls the prior path without additions. New verbose writer only accepts sealed FixtureReviewEntry, checks canonical raw ID/full hash and reuses the actual validated Candidate non-contextual compute calculation. Input verbose omitted; output verbose included for exactly recognized current standard P2PK, ECDSA P2PK, P2SH, omitted for nonstandard script according to official class/extraction. Private helpers cannot supply arbitrary compute mass from outside codec package. Public metadata does not confer spending authority.

The custom historical wrapper retains exact row/root/generation, ready/tracked counts and historical_only=true/current_membership=false, now includes converter_verbose_verified=true and network_profile="devnet"; verbose_omitted is false/absent. This means only the scoped official converter entry fields verified here, not a current or live Rust process's mempool.

## Independent exact verification

Independent Python implements the pinned original formula from source using genuine publicly archived transaction JSON and verifies the original ID/hash pins from earlier archive receipt. Computes address payload and independent cashaddr checksum, agrees with previously SDK-verified public Devnet address. Generates exact official RpcMempoolEntry and KaspadResponse messages using the official protoc schema with complete converter fields, including actual source1984 transaction presented only in a separate sealed archive fixture as a counterfactual missing-input orphan: fee None in typed report, protobuf fee default zero, isOrphan true, compute mass independently known. **No orphan is falsely inserted into the actual live recipient:** prior recipient negative fixture still refuses missing inputs. Separate actual native test uses native persisted root4996 and genuine public O source to check the above projection. Pure output script tests use P2PK original and bounded synthetic ECDSA/P2SH class templates, plus nonstandard omitted controls. ECDSA/P2SH controls are structural scripts, not newly signed spend or claim of actual observed transaction.

Same previously verified native relay recipient PID opens the live read-only archival RPC endpoint; no data injection. Exact official protobuf bytes and independent curl query results for original row4996/5000 (normal/nonready) 39 calls, 24 archive-wrapped replies reflecting the enriched projection, six unchanged official current-unavailable errors, nine expected protocol refusals. Current official RPC route remains explicit unavailable and never emits historical success. No claim of actual historical mempool observation, live-node sync, or a separately executed Rust converter process; exact pinned Rust source contracts and independent official protobuf fixture parity, verified Blood native.

## Reproduce

Blood 0.0.22, LLVM/Clang19, Python3, official protoc, curl HTTP/2/Linux user+PID+net namespace; exact prior public source and fixture materializers.

    python3 blood-port/cli-replay/fetch_public_corpus.py
    TMPDIR=/path/to/isolated/workspace blood-port/archive-relay-mempool-verbose-rpc/test.sh

No previous source changed. Single disposable source stage and native fixture root. No binary shipped.

Native separate test also compares the prior structural encoder's O fixture bytes after the shared encoder refactor; exact unchanged structural output. The live query harness serializes distinct curl calls by waiting for the native server connection-closed marker (initial ungated test encountered one loopback connection-reset between consecutive error replies; full clean marker-gated rerun passed with the same native executable).
