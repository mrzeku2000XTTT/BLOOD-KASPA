# Genuine mixed official Rusty Kaspa / native Blood RPC comparison

Actual standalone native Blood read-only client received 14 real RPC
responses from official Rusty Kaspa v2.3.0 and the same client received
12 live replies from the previous native Blood server. Both ran in
separate processes on an isolated loopback-only namespace. No external
peers, public RPC, wallet, signing, mining, broadcast, chain sync, keys
or funds. Rust is a disposable reference executable, never shipped
with the Blood implementation.

## Official client availability

Verified the exact official release [v2.3.0 Linux AMD64 asset](https://github.com/kaspanet/rusty-kaspa/releases/download/v2.3.0/rusty-kaspa-v2.3.0-linux-amd64.zip)
against previously verified GitHub asset SHA256
`f5a1c54264bf7f663c71e3bb015b0224f4f02a19df6ef85f19fae68272c0752a`,
49,613,403 bytes, tag commit
`2607c4629fe3eddad4e957247c6955358fc96e04`.
The archive contains exactly bin/kaspa-wallet, bin/kaspad,
bin/rothschild and bin/stratum-bridge. No standalone compiled official
gRPC client is present; Rust toolchain not available in PATH. The
official simple gRPC client is source-only, and the general CLI uses
wRPC. Wallet, load and bridge executables were never extracted or run.
Only exact pinned daemon ELF, 42,979,552 bytes, SHA256
`1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899`
was extracted to disposable scratch. Verified actual version/help and
required flags before any daemon launch.

The meaningful opposite-direction interoperability gate is therefore
a **Blood client against actual official Rust RPC server**, not an
official Rust client against Blood. The same native Blood executable is
then used against our prior Blood implementation; a fresh source-only
build of that prior server was used without modifying any code.

## Isolation and safe methods

Fresh `unshare --user --map-root-user --net --pid --fork --kill-child=KILL`
namespace, Python PID1, exact different network inode, only lo interface,
no external IPv4 route, no other IPv6 interfaces, sanitized temporary
HOME/config/application data, two exact localhost listeners, external DNS
and peer discovery disabled, outbound peer count zero, UPnP off, one local
RPC connection, no P2P client. Rust reference starts fresh TN10 genesis
at explicit local ephemeral peer and RPC endpoints, no user DB, no wallet.
Before and after client, check only those expected listeners. Check
isolation after all children and clean reference shutdown rc0.

Native Blood client accepts only numeric localhost port and one fixed
read mode; no arbitrary request payload, address, endpoint, method or
credentials. Uses previously verified official Blood gRPC runtime over
h2c `/protowire.RPC/MessageStream`, one message at a time, bounded
4 KiB reply, 2-second connect and 6-second call deadline. Exact
uint64 IDs and reply fields checked by Blood. Receives and records
14 public read responses, including original source data:
GetCurrentNetwork, GetInfo, GetServerInfo, GetSyncStatus, GetBlockCount,
GetSink, GetSinkBlueScore, Ping, GetBlock genesis header, GetBlock genesis
with coinbase, unknown zero hash, unknown historical archive hash,
GetBlockDagInfo and read-only unimplemented GetSubnetwork. No write
operation ever sent to reference. Every response independently decoded
using original pinned schema/protoc and canonical structural parser.

## Measured comparison (verified actual reference replies)

- The full core genesis header field maps **match exactly**.
  The full core coinbase fields **match exactly** after excluding the
  additional actual Rust verbose transaction projection. Rust's verbose
  transaction ID, full hash, containing block hash and timestamp also
  verify against independent source genesis values. Rust has block
  verbose data while the prior Blood lab deliberately omits it.
- Same testnet network type, full testnet-10 server ID, false sync/indexed
  state, empty initial mempool, message ID support, configured genesis
  sink and blue score zero. No claim of real live network tip.
  Actual Rust server version is 2.3.0 and API 1/1; prior Blood lab
  advertises its own version and API 0/0, no P2P identity or notification
  capability, deliberately not an impersonation.
- **Important genuine count difference:** official GetBlockCount is
  0 blocks / 0 headers in this fresh reference. Its implementation is
  estimated DAA-score difference between retention root and virtual /
  header tip, excluding non-DAA blocks. Previous Blood lab reported
  1/1 because it counted the stored authenticated genesis. Both actual
  results observed; previous lab is not exact official API parity.
- Genuine Rust GetBlockDagInfo: network name `kaspa-testnet-10`;
  local estimate 0/0; only genesis tip and virtual parent; pruning point
  and sink genesis, virtual DAA 0, PMT 1633687894966, difficulty
  65536.00781250093 (IEEE double LE `400000200000f040`). This difficulty
  also independently computed from actual public compact target and
  pinned maximum difficulty target constant. Previous Blood server
  returned real gRPC Unimplemented (12).
- The read-only GetSubnetwork request returned official typed RPCError
  "Not implemented", while previous Blood service returned gRPC
  Unimplemented (12). Unknown/archived requests returned typed errors
  on both servers, with distinct messages; no untrusted block admitted.
- Source-only follow-up parity adapter can use these actual captured
  responses as regression oracles, with derived count estimates and
  genesis-only DAG fields rather than copying a canned response.

## Verification and reproduce

**check OK, lint zero; 2/2 VM and 2/2 native unit tests; actual official
mixed reference process, actual Blood process, two separate Blood
unsupported-query process checks passed.** All 14 reference replies
were independently schema-decoded; all 12 Blood live replies match
prior independent exact protoc vectors. Actual wire hex, digest,
decoded text, per-process outcome and comparison are in
`VERIFICATION.json`. `REQUESTS.json` contains exact fixed read vectors;
23 new pinned source fingerprints plus prior verified RPC dependency
chain checked. Native program only source, binaries and disposable
network/test DB not retained.

```sh
export TMPDIR=/absolute/private/workspace-scratch
mkdir -p "$TMPDIR"
python3 verify_reference_rpc.py --blood /verified/blood --native \
  --reference-zip /verified/official-v2.3.0-linux-amd64.zip --receipt VERIFICATION.json
```
Use verified compiler Blood 0.0.22 / staged Clang 19, original protoc
3.13.0. No downloads by harness. No unsupported inference of an official
SDK client or general RPC/full node compatibility.

Pinned primary source:
[RPC schema](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/rpc/grpc/core/proto),
`rpc/service/src/service.rs`,
`rpc/service/src/converter/consensus.rs`,
`consensus/src/consensus/mod.rs::estimate_block_count`,
`rpc/grpc/core/src/convert/message.rs`,
`rpc/grpc/examples/simple_client/src/main.rs`,
`kaspad/src/{args,daemon}.rs`.
