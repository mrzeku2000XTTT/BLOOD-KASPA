# Offline current-version peer header transport

Decode the pinned Rusty Kaspa 2.3.0 `BlockHeader` protobuf and a nonempty `BlockHeadersMessage` chunk into the existing typed Blood header, canonical consensus hash preimage, and public BlockHash digest. The nested workspace reuses exact byte-identical copies of the prior header parser/encoder/hash implementation. No socket, public peer, mining, RPC, IBD, signing, broadcast or publication.

**This is structurally validated wire conversion and independent public hash parity, not header consensus validation, PoW verification, DAG ancestry, trusted pruning, or acceptance.**

## Exact pinned sources

- [p2p.proto](../../protocol/p2p/proto/p2p.proto): BlockHeader fields include compressed parent runs `parents=12`, each BlockLevelParents repeated Hash field 1 and cumulative_level field 2. BlockHeadersMessage is repeated BlockHeader field 1. [messages.proto](../../protocol/p2p/proto/messages.proto) places BlockHeaders at oneof tag 41.
- [Wire conversion](../../protocol/p2p/src/convert/header.rs): version converts into u16, cumulative level into u8, mandatory roots/commitment/pruning point are Hash32, timestamp is signed int64 on the wire but nonnegative u64 in the domain, bits u32, nonce/DAA/blue score u64; work is variable BE Uint192. [Hash conversion](../../protocol/p2p/src/convert/hash.rs) checks exact width, [Uint variable BE conversion](../../math/src/uint.rs) accepts up to 24 bytes including leading zeros and normalizes by padding.
- [CompressedParents](../../consensus/core/src/header.rs): first cumulative level is nonzero, levels strictly increasing, consecutive runs differ (maximally compressed), expanded parent total <= 255 * 2048 = 522240. A run ending at cumulative N repeats its list for all levels since the previous cumulative end. The hash uses the **expanded** levels in order, not compressed wire form.
- [Consensus header hash](../../consensus/core/src/hashing/header.rs), [prior Blood implementation](../header-parser/README.md): existing pure capability-free canonical Header preimage + public BlockHash BLAKE2b. [v10/v11 headers flow](../../protocol/flows/src/v10/request_headers.rs) targets 20 MiB headers chunks, and [IBD consumer](../../protocol/flows/src/ibd/streams.rs) rejects an empty BlockHeaders chunk, requiring DoneHeaders instead.
- The dependency snapshot policy is the same as peer-message-stream. Four original source/manifest files are copied exactly from `header-parser/` and their byte equality plus recorded SHA256 are checked by the oracle. This nested workspace avoids changing older packages; consolidate later in a shared workspace.

## API and scope

Namespace `kaspa.peerheader`:

- `decode_header(data: [u8]) -> Option<HeaderWitness>` parses a nested protobuf BlockHeader body. A successful result contains `header` (the actual reused canonical Header struct with expanded levels, fixed 24-byte BE work), `canonical` (existing consensus hash preimage), and `hash` (public BlockHash of that preimage). Validate required Hash32 fields, nonnegative timestamp, widths, compressed-run progression and maximum expanded count **before expanding each run**. Reordered known fields accepted, repeated parent runs kept in source order.
- `matches_header_hash(body, expected)` compares computed digest with separately supplied 32-byte expected value. No digest in the wire message is presumed trusted.
- `decode_headers_chunk(body)` parses the nested BlockHeadersMessage body for tag 41. Return ordered witnesses; malformed member rejects whole chunk. Empty chunk refused. This can be used with an already-extracted opaque payload from peer-message-stream, but does not invoke a real header sync flow.

Lab bounds: 20 MiB input for a single header or entire chunk, maximum expanded parents 522240 as Rust, 1024 headers per chunk, and 20 MiB aggregate canonical preimages in output. Aggregate canonical bound is checked before keeping each decoded header (temporary allocation can include one extra candidate and expanded parents). Caller must enforce transport/session memory budgets as well. Strict subset rejects unknown/wrong-wire fields, duplicate scalar/mandatory fields, nonminimal varints, truncated spans, and noncanonical nested Hash encoding even where generic protobuf would tolerate alternative representations. Accepts explicit defaults and BE work zero padding as the conversion does. No serializer for outgoing protobuf, no full wire-schema recursion, no general protobuf library, no header ancestry or consensus proof.

## Offline replication

From this directory (workspace root):
```sh
blood check .
blood lint .
blood test . --engine vm
python3 verify_headers.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# With supported native compiler/linker:
python3 verify_headers.py --blood /absolute/path/to/blood --native
```
Use TMPDIR in an appropriate writable workspace scratch directory for larger builds. Oracle creates a disposable nested workspace and isolated DB.

Executed with verified Blood 0.0.22, libprotoc 3.13.0 and staged Clang 19:
- 10 static tests: checked-in actual TN10 genesis protobuf decodes to published hash; every truncation prefix rejected; compressed run expansion, cumulative width/order/coalescing and expanded parent bound; negative timestamp/width overflow, BE work, required hashes, invalid nested fields; ordered chunk decode and empty/malformed chunks.
- Independent Python script reads pinned archive consensus header vectors and public fixture preimages, parses the expanded canonical byte representation separately, run-length-compresses adjacent equal parent lists with Python groupby, serializes the **original protobuf schema with protoc**, and uses Python hashlib's independent keyed BLAKE2b public hash.
- Six representable archived canonical fixtures; one fixture with a timestamp above signed-int64 maximum excluded because upstream conversion cannot serialize it.
- Five complete public TN10 headers matched their archived advertised public hashes. Five incomplete REST projection preimages re-created their own independently calculated digest but **did not match** their advertised hash (negative witnesses, not accepted headers). One synthetic compressed-run/padded-work case; independently serialized three-header real TN10 chunk; nine malformed schema-generated headers.
- **37/37 VM and 37/37 native** (10 static + 27 independent fixtures), check OK, lint zero findings; all four dependency snapshots matched byte-for-byte.

All fixture bytes originate from archived public data or synthetic protoc text. There was no fresh query to TN10 and no peer connection.
