# Native Blood daemon argument/config inspection

Distinct original Rusty Kaspa 2.3.0 CLI/daemon configuration port,
not a daemon startup command. Existing core-workspace/node-cli
only recognizes the explicit testnet10 offline selftest and rejects
live startup; this new reusable bounded parser handles the
configuration decisions separately. No prior source changed.

    bloodkaspad-config inspect-daemon-config --cpus=4 --fd-limit=8192 -- --testnet --netsuffix=10 --ram-scale=0.3 --rocksdb-preset=lowio

Actual original network selection, default mainnet (the pinned
original has no explicit --mainnet flag), testnet suffix10 default,
devnet/simnet, rejection of incompatible flags and actual Params
support. The original NetworkId maps testnet suffix12 to P2P16311
and other suffixes to16411 but pinned Params supports ONLY suffix10;
unsupported suffix never becomes a valid inspection result. Preserve
the original independent RPC port/type distinctions. Explicit caller
CPU and FD context models the original dynamic default thread count
and FD budget, not probing/changing actual process OS resource limits.

Selected exact supported option names:

- --testnet, --devnet, --simnet, --netsuffix=N
- --async-threads=N (-t=N), --outpeers=N, --maxinpeers=N,
  --rpcmaxclients=N, --max-tracked-addresses=N, --ram-scale=F,
  --retention-period-days=F, --rocksdb-preset=default|hdd|lowio,
  --rocksdb-cache-size=MB, --rocksdb-wal-dir=PATH
- --appdir PATH (-b PATH), --logdir PATH, --nologfiles,
  --loglevel=LEVEL (-d=LEVEL), --configfile PATH (-C PATH)
- --connect=IP[:PORT], --addpeer=IP[:PORT] (repeated original Append),
  --listen=IP[:PORT], --externalip=IP[:PORT], --nodnsseed,
  --disable-upnp, --nogrpc
- --utxoindex, --covenant-index, --archival, --reset-db, --yes,
  --override-params-file=PATH, --unsaferpc, --enable-unsynced-mining,
  --enable-mainnet-mining (deprecated upstream flag/default),
  --sanity, --perf-metrics, --perf-metrics-interval-sec=N

All options are inspected configuration or requested intent only.
In particular reset/yes/mining/unsafe RPC never execute or grant
authority. No override parameter content is read; report base Params
support, override request only. No directory creation, live listen,
peer connection, OS FD changes, actual async runtimes, RocksDB
allocation, mining, or state writes.

## Bounded parser/parity scope

Original CLI required-equals numeric and value flags, short syntax,
u32/usize bounds, duplicate scalar rejection, literal IPv4/IPv6
addresses via pure native IP/socket parser (no DNS), selected
KASPAD_* environment names and original selected field precedence
CLI > environment > config > defaults. Actual original ignored
TOML override-params-file and externalip in Args::parse are preserved.
Flat TOML subset: root-level supported scalar keys, decimal values,
standard quoted strings and compatible single-line string arrays,
comments/decimal underscores; max16KiB/128 lines, duplication/
unknown fields refused. No general TOML tables, multiline strings,
unknown fields, arbitrary source extensions or full Clap help
facsimile. Unsupported original options or unrecognized KASPAD_*
environment input explicitly refuse rather than pretending full
configuration compatibility. Config path read-only nofollow; no
symlinks or oversized files. Nonfinite/overflow values safely refuse
before original panic/cast/unsafe resource allocation (NaN is
accepted by original lexical f64 parser but deliberately rejected).
A valid inspection does not prove an OS resource/startup configuration
can operate.

Original numeric/semantic composition: network conflict and Params
support; original covenant-index requires utxoindex, mixed connect
and addpeer, mixed logdir and nologfiles; exact 0.1..10 RAM range,
expanded address bound14,680,063/default1,835,007; FD arithmetic
from original main, utxoindex FD tenth; original case-insensitive
RocksDB preset selection, default constant mem64MiB, lowio scaled
256MiB..1GiB, HDD/lowio configured/default scaled cache and 64MiB
floor, explicit default preset cache ignored; minimum retention2
days on nonarchival and original ceil millisecond conversion;
archive retention ignored; override params mainnet refusal before
reading requested path. These are exact original reference formulas,
not Blood storage allocation promises.

## Original reference and measured verification

The tiny Rust adapter compiles selected exact extracted original Rust
methods/expressions over equivalent minimal typed stand-ins, including
Args::network, NetworkType/NetworkId ports and formatting, Params
network match, validate_args, tracker expansion, RocksDbPreset parse/
mem budget, configure_rocksdb, main FD arithmetic and retention
arithmetic. No Cargo, database, daemon or networking linked. The
full original Clap/TOML parser is NOT compiled into this adapter:
separately verify actual official pinned native kaspad lexical
controls in private isolation. Each normal parser control appends
a guaranteed fatal unknown sentinel, so even valid prefix arguments
can never reach actual daemon startup. Help/version control also
includes sentinel. No accepted configuration runs original daemon.

Actual 93 native Blood CLI cases (50 valid inspections /43 refusals),
72 independent compiled-original-method result comparisons; 27
actual original parser-only controls (25 fatal sentinel lexical,
help/version). Includes original boundary/invalid configs,
CLI/env/config precedence, explicit env-selected config and CLI
config over env, original unused suffix behavior, case-insensitive
preset and FD/cache/memory/retention limits. All config fixtures
unchanged; actual prior original binary never reaches daemon; no
network listener or new database. Native check/lint0, VM4/4 and
native4/4. New native reader
627e0c81b2904317780654c0c9a62c0a7c8ab65fc5e6e6295596b0d8fc057a0e.
Exact compiled original method adapter
ee8c3354da2da9a2d1eabb5b1f8c768cadb0983e159a8ee3c6ff6d1f6edd1f4f.
RUST-METHOD-REFERENCE.json contains source/method digests, not
compiled binary. VERIFICATION.json is inspectable native configuration
results, no raw network capture or actual daemon databases.

## Reproduce

    python verify.py --blood /verified/blood --rustc /verified/rustc --original /verified/kaspad --scratch /private/new --receipt /private/verification.json

Requires pinned Blood0.0.22/LLVM19/Clang19, previous verified Rustc
1.85.1 toolchain, exact original pinned Rust source tree and official
local v2.3.0 binary
1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899.
No download or installation by this package, source only. Runs
independent local process tests in fresh user/network/PID namespace
with no public route. No raw capture, binary or database distributed.
