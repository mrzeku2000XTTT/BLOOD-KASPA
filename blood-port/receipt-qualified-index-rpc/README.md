# Existing qualified archival index -> official protobuf read projection

This is a **local serialization-only consumer** of the prior opaque ReadSession from the authenticated bounded Custom450 historical archive (skip-PoW). It is not another network RPC server, no new store, no current block/UTXO admission, no spendability claim. The native process reads an official KaspadRequest protobuf file and emits exact KaspadResponse bytes on stdout, or refuses with no response bytes. Query and fixture-only writer are built separately. No sockets, public peers, funds, private keys, signing or current consensus.

## Reuse actual existing serializer

RPC-SOURCE-SHA256.txt pins the existing archive-dynamic-joint-rpc/query.blood and archive-dynamic-joint-rpc-body/body.blood. The stage extracts the actual bounded request parser, varint/text/length-prefixed writer, hash decoder, response wrapper and error emitter **unchanged**. It extracts the actual header projection with only the input signature adapted from the old archive-history Block to the exact raw canonical header, ID, UTXO and sequence commitments supplied from the existing sealed index block read. Header hash re-parse and commitment checks, field numbers, optional field semantics, and blue-work hex encoding remain the existing code. The typed transaction emitter (including v0 sigops vs v1 budget, optional bytes, canonical fields and bounds) is used verbatim from the existing RPC body source. Pure source extraction during staging avoids a newly committed independent serializer or the old unrelated dynamic receiver/store dependency.

GetBlock first calls the existing qualified cold read's get_block, which rebinds immutable source/header/body/Merkle/typed transactions to the exact current archived identity. The original RPC helper emits header and optional body, not invented current or verbose node data. The prior canonical body check remains in the read owner; the new encoding layer never accepts unbound caller-supplied transaction bytes. The same immutable archived block has the same protobuf projection from either sibling, but an old read identity is refused even if the original UTXO and sequence commitment are unchanged.

GetVirtualChainFromBlock obtains the already-qualified existing chain-state view and uses the existing owner's selected-parent common ancestor and ordered removed/added rows. Exact original IDs are included in the official repeated removed/added fields. It rejects unsupported accepted transaction IDs and confirmations rather than synthesizing them.

Both methods require an exact clean recovered read session; before response delivery they re-open the same previous source/catalogue, revision, selected path and physical image. The existing serialized single-writer contract remains; no multiwriter/simultaneous modification guarantee. The local current-route exercise cannot return the archival header/body. Known archived evidence and unknown hashes get the actual existing node RPC refusal strings; current virtual chain/count/DAG data unavailable receive typed RPCError. Write/subscription or unsupported methods fail without output. There is no actual current RPC listener or current sync.

## Independent official bytes and cold-process tests

The verifier uses the pinned official Rust reference protowire messages.proto and rpc.proto at commit 2607c4629fe3eddad4e957247c6955358fc96e04 with protoc. The expected original header and transaction text are produced from original public archive JSON and prior independent source-pinned identity oracle, never from Blood output. The exact existing independent transaction-field text mapping is also reused. Each positive output must match the independently encoded official byte sequence and roundtrip through protoc decode/encode.

- 50 fresh native subprocesses: three separate qualified fixture writes plus 47 native read/refusal invocations.
- 35 byte-exact official KaspadResponse values, including 9 complete original block responses (18 transactions), 3 header-only, 12 exact selected-chain hash diffs, 7 typed current-route refusals, 4 typed archive lookup/optional capability refusals.
- Real archived row220→222→221. Equal-root sibling transition changes selected path, read identity and ordered chain response. Row222 and row221 root and sequence remain equal. Old read identities refuse (both GetBlock and chain), and an already-open stale ReadSession is exercised through actual native owner test after the sibling transition.
- Duplicate ID, malformed/truncated hash/request, oversized request, submit, unsupported current DAG on archive route, and corrupted private catalogue refuse. All 47 local read/refusal calls compare the exact three persisted files before and after; no mutation.

This verifies exact original archival RPC consensus-field payload/chain encoding, not full optional current status/verbose response behavior, transport interoperability, current network sync or current-authorized acceptance. Equal-root sibling proof is archived/read-only. The original final root remains c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59.

## Reproduce

Blood 0.0.22, verified staged Clang/LLVM19, pinned Rust reference and installed protoc or vtkprotoc-pv5.13. No dependency fetching. Owner-only build excludes CLI and fixture writer. The verifier stages exact pinned previous owners, tests them, builds the private serialization-only executable and separate fixture-only writer, and runs all subprocesses in a distinct user/network/PID namespace.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-receipt.json
```

Optional --accepted, --join, --partition, --prior, --crash, --query override the published preceding source-only package locations. VERIFICATION.json includes exact source checksums and actual result message digests, not captured private runtime files.
