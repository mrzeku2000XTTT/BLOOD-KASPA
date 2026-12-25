# Independent native TN10 IBD header progression regression

North Star: independent Blood implementation of the same Kaspa protocol, including actual current-state validation and synchronization. This regression covers a bounded **untrusted header transcript**, optional antipast, an independently pinned reconstructed historical range joined to the persisted current source, and a real isolated configured-genesis empty-range diagnostic. None of these is an accepted current chain, selection/finality, independent consensus validation, admitted header, body fetch permission, or synced node. No external peer contact, funds, signing, mining, keys, mainnet or remote mutation.

## Independent oracle

Pin official Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04` and exact original messages/p2p schemas, request_headers, request_antipast, IBD streams/flow. `generate.py` reads exact public Git objects without fetching, verifies SHA256 and implements an independent Python canonical header preimage using struct packing and keyed BLAKE2b BlockHash. It confirms 14 real historical headers from the pinned local public archive (SHA `6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac`): a distinct 12-block single-parent chain DAA 658139763–774, one same-parent sibling, another unrelated archived row. Independently execute protoc 3.13.0 to serialize 71 exact protocol fixtures; these are reconstructed packet bytes from historical header content, not actually received historic peer messages.

- RequestHeaders field45 contains exact low/high Hash32 endpoints with blank or specifically matched route. Each nonempty BlockHeaders41 chunk requires exact blank RequestNextHeaders42 `d20200`, including the chunk reaching high; only then may DoneHeaders43 be observed (`da0200` blank route) with correct endpoint and route. Separate optional RequestAntipast55 requires one nonempty chunk containing the specified relay then Done, no field42.
- A 11-header full range uses independent exact three chunks. A second test joins three consecutive independently requested ranges alternating route77 and route0, anchors each low to prior high, then observes the separate real archived sibling structurally as antipast. All observed raw bytes, directions, order, timestamps, hashes and counts compared exactly.
- Wrong request/mode/protocol/clock/endpoint, malformed raw bytes, inbound/outbound route confusion, duplicate low or repeated headers, nonempty equal range, omitted or duplicate mandatory credit, early/partial/missing high/terminal, wrong continuation low/prior known high, range limit, antipast wrong sink/known relay/missing relay/wrong route/premature Done/ordinary credit, byte limits and idle/total time. Captured header order is a **structural observation**: deliberately reordered historical first chunk can be represented untrusted exactly as seen, not accepted as topological/consensus history. The integrated source-chain negative separately rejects that reorder rather than allowing raw transcript success to promote authority.
- Capture and Observation opaque constructors are inaccessible outside their package (two actual expected compiler privacy refusals).

## Measured pure parser verification

Blood 0.0.22, pinned production capture SHA `c16c92427456ffa402df16979c7903f4cba07f29e488170a935941d6b3753c3e`: **15/15 VM and 15/15 release-native**, check passes, zero lint findings, exactly two external-namespace compiler privacy refusals. Independent test package stages only original header parser, envelope decoder, official protocol shape code and the production capture with no capabilities. Initial 13-group native suite passed; one VM test exhausted its per-test byte budget across six repeated complete captures—not an assertion failure. Splitting the same antipast cases into smaller independent groups yields the final 15/15 on both engines. See `grouping-preflight.log`, `verification.log`, `fixture-receipt.json`. No network or locally admitted headers used by pure tests.

```sh
BLOOD=/path/to/blood ./test.sh /path/to/pinned-rusty-kaspa-git /path/to/protoc
```

## Native runtime and reconstructed archive QA

`verify_native.py` prepares isolated fresh local reference with outpeers=0, no DNS seeds/UPnP, exact pinned Rust binary, no external interface/routes. Reuse the independently calibrated loopback H2/gRPC wiretap from the completed trusted-native regression; gzip observer decompresses only for independent exact application byte comparison, never modifies forwarded data. Observe exact locator field53/54, actual RequestHeaders45 genesis=genesis and exact blank Done43, no body/antipast/credit. Native receipt must keep current blocker NeedCompletePeerProof, current target and generation identical, local known status only the configured genesis; all current header/sync/import/follow-on permissions false. Additional pre-socket malformed/wrong pin/stale state checks and deterministic copied-state marker swap after receiving genuine Done43 but before forwarding it challenge post-transfer authority recheck. Original and copied state checked byte-for-byte, no writes except controlled QA marker swaps restored afterward.

`verify_offline.py` independently recreates actual persisted source rows DAA 658139613–616 using the same original local public archive, canonical BlockHash and official protoc—not the acquisition worker's generated raw vectors. Forms explicit KBNHDR01 direction/length/digest-bound fixture; exact positive 3-row or different route-zero 2-row subrange must remain source-only, not locally authenticated or actually historically observed. Recomputed wrong bundle magic/length/direction, pin, partial, order, credit, route, duplicates, structural reversed sequence, and a complete real but unrelated archive range must refuse. Every native offline execution stays packet-free and preserves original/copied state.

Use the same shared native binary; no second heavy build. Run in separate fresh user/network/PID namespace:
```sh
outer="$(readlink /proc/self/ns/net)"
PYTHONDONTWRITEBYTECODE=1 unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 verify_native.py /path/to/node /path/to/pinned-kaspad /path/to/hydrated/source \
    /path/to/older /path/to/latest /scratch/new-work /scratch/receipt.json \
    --outer "$outer" --protoc /path/to/protoc

outer="$(readlink /proc/self/ns/net)"
PYTHONDONTWRITEBYTECODE=1 unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 verify_offline.py /path/to/node /path/to/hydrated/source \
    /path/to/older /path/to/latest /scratch/new-work /scratch/receipt.json \
    --outer "$outer" --protoc /path/to/protoc
```
Measured native integrated outcomes are below. Full current header consensus validation and genuine current-peer history acquisition remain separate required milestones.

## Measured integrated native results

**31/31 additional actual integrated cases passed** using one shared production release binary: 8 genuine-local-reference/preflight/cross-generation cases plus 23 pinned offline reconstructed range cases. The genuine reference wiretap observed the exact one-stream locator53 request and response54, RequestHeaders45 with identical configured-genesis low/high, and actual blank Done43; no nonempty header chunk, continuation, body, trusted, anticone, SMT, or UTXO request. Six incorrect flags/port/source pins/stale-generation preflights refused with zero packet/byte changes and zero TCP accepts. In the adversarial actual-transfer case, the genuine Done43 was observed and withheld from the copied-state client while the exact three older coherent active markers were swapped. The native client subsequently refused stale authority and the disposable original markers were restored. No current candidate auth, sync, follow-on or import. See `NATIVE-VERIFICATION.json` and `native-runtime.log`.

The independently re-encoded persisted historical range returned 3 exact canonical source headers in two chunks with two blank credits, route73. A different route-zero subrange returned two exact source headers in one chunk, proving the implementation is not hardcoded to a single fixture or route. Both label historical clock/current network observation false and locally authenticated count zero; the current blocker stays NeedCompletePeerProof. The remaining **21** wrong-input cases refused, including recomputed malformed/truncated/oversized bundles, pin, direction/credit/route/terminal/partial/duplicates, structurally complete but reordered persisted canonical headers (refused the source-only consecutive-parent check), a complete genuine alternate archived range outside the persisted source, and stale active generation. All 23 offline cases performed zero network packet/byte changes, preserving original input pin and actual state. See `OFFLINE-VERIFICATION.json` and `offline-runtime.log`.

Across both actual runtime suites all 29 older and 70 later original state files and each 70-file disposable test store stayed byte-identical or underwent only the explicitly controlled temporary marker swap restored afterward. No unexpected file writes, public connection, current history acceptance, snapshot import or sync. Pure 15/15 VM + 15/15 release-native, 2 compiler privacy refusals, and 31/31 integrated actual cases are precise bounded evidence, not a full Kaspa parity or current-header admission claim.
