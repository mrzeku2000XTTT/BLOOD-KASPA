# Two independent native archive peer failover (source-only publication)

Additive Blood 0.0.22 archive-only lab. Distinct endpoints on literal
127.0.0.1 in a private Linux user/PID/network namespace, not a production
peer discovery or public routing manager. No current/public peer, state
admission, wallet, signing, mining, broadcasting or active UTXO write.
Dedicated lab Version/Ready/Ping/Pong identity is not cryptographic
authentication. Archive proof qualification remains distinct from address
metadata and peer identity.

## Same independently verified archive history

Two independently launched archive reader processes each receive the
original 459 upstream actual proof/trusted/UTXO/SMT/ordinary messages
from independent producer processes, pass the existing full Blood proof,
original depth, virtual and durable archive state gates, and serve canonical
original history. Their proof and 422-row state roots, generations,
and exact all 43 files must match during the complete experiment. Both
serve the original public Custom450 Devnet skip-PoW source, not current
consensus or mock preloaded response envelopes.

The independently launched discovery seed sends a single exact canonical
un-routed Addresses response containing both local archive endpoints
(41002,41001 in that observed order). These are actual native listeners
in the isolated namespace; the requester receives only the discovery seed
port, not either archive peer CLI location. The existing lab-only manager
validates the complete response and selects the eligible lowest-failure
then lower-port candidate. A different endpoint must be selected after
explicit retirement of the first unavailable source. Only one outstanding
selection/connection registration at a time. Each actual registered lab
peer binds distinct endpoint plus observed dedicated identity and fresh
challenge; duplicate active selection/registration and previously
registered same endpoint/identity are refused. This two-entry registry
is a scoped test, not full production routing or cryptographic identity.

On actual A Unavailable mid-batch, 11 checked bodies remain transient.
A is explicitly retired in the address manager and registry; B is
independently selected with a new actual TCP h2c connection, distinct
known lab ID and fresh challenge. Graph qualification uses prior exact
original locator/header/body logic. A successful peer B must match the
complete cached canonical candidate graph and all cached bodies.

Negative-only B modes issue a wrong-network Version, duplicate earlier
A identity from a different endpoint, or a genuine alternate shorter
retained selected locator high316 rather than cached high320. The latter
is a different candidate range from the same original sealed history,
not a fabricated header or claim of a different consensus fork.
The client still independently negotiates this exact original shorter
selected range and refuses the different cached high before any new
header/body request. The independently derived oracle obtains both
original path and exact protobuf frames from the pinned original source.
A separate duplicate-address response is rejected transactionally before
opening any archive connection.

See ORACLE.json for exact retained source, endpoint response frames and
shorter original selected-range locator frames. See pinned
protocol/flows/src/ibd/negotiate.rs, v10/request_ibd_chain_block_locator.rs,
v10/blockrelay/flow.rs, original address flow v10/address.rs
(shared by v11), original protobuf and components/addressmanager/src/lib.rs.
The Rust production manager excludes loopback; the laboratory deliberately
accepts only exact localhost and never authorizes current state.

## Reproduction

Use test.sh with BLOOD absolute verified compiler and pinned native LLVM19
environment, fresh scratch and Linux private user/PID/network namespace
support. Builds both peer roles from exact staged source, runs native and
VM tests, compile privacy probes, absence checks and actual native role
connections. The previous exact producer executable can be reused if
checksum-equal (as in the verified run). The full official 2500/2501
address stress passes natively but may exhaust pinned VM 64MiB allocation
budget, which is recorded explicitly rather than silently passed.

The requester contains only independently verified original local
rows1–211 and configured genesis, no future expected remote frame data.
Only external oracle and verifier receive expected raw response bytes.
The prior raw actual receipt is withheld locally and is not published. Its
SHA-256 is `423dd20d0ecc5f7a42a735552887aaa3865fc5bdc5bed2e25e01231bdd5bb1d6`.
This source-only package intentionally contains no raw or compressed prior
failover capture and no materializer for it. The previous runtime report
is a record of the private verification, not evidence a reader can fully
reverify from that digest alone. Run `test.sh` against pinned public archive
inputs and exact staged source to regenerate independently checked native
isolated sessions and new local raw/summary receipts; the withheld capture
is not required for reproduction. No compiled executable or private proof/
state scratch files are delivered.

## Actual verified outcomes

Two independently launched native archive reader processes, A PID35 and B
PID496, each received the exact original 459 upstream messages from separate
native producer processes and independently verified the same archive
identity de3ac3085990084ee893028a8a03fa568cb4cc876ea64dd8ad937c07553d4778,
state root 7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1,
proof and virtual/state/depth generation. The original physical 8 proof files
and 35 state files in each service were byte-identical across both directories
and remained byte-identical across every real connection. The test confirmed
the exact private namespace listener set at each startup and after shutdown.

| Case | A actual application requests/replies | B actual application requests/replies | Outcome |
|---|---|---|---|
| Full failover | 14/23, 11 checked bodies then Unavailable | 25/109, full graph requalification and 97 new bodies | A retired, B distinct active registry entry; exact108/216, 15 body batches |
| Wrong network | 14/23, A retired | 0/0, wrong-network handshake refused before Pong/registration | No Acquired |
| Duplicate identity | 14/23, A retired | 0/0, fresh Pong but duplicate earlier ID on distinct port refused in registry | No Acquired |
| Stale original range | 14/23, A retired | 4/4 genuine original shorter-high locator exchange | Cached high mismatch, no score/header/body requests or Acquired |
| Duplicate address | 0/0 | 0/0 | Actual discovery response rejected before archive dial |

Five actual discovery connections and eight actual independent archived
peer connections were checked in private isolation. Every original
application wire message matched exact unrelated native endpoint logs and
independent official protobuf oracle. Role B's wrong-network Version is
a deliberate lab configuration and real handshake refusal; raw handshake
Version packets are not asserted to be independently captured. Registry
capacity and observed IDs, unique challenge checks, and same active-port/
identity duplicate refusals are direct native checks, not cryptographic
authentication. Stale-range B is genuine selected original block316, not
a conflicting fork asserted to be current. The exact immutable same root
archive source is a separate proven gate, not inferred from address data.

Native 7/7; VM 6/7 with one pinned 64MiB large-address allocation-budget
refusal, not an assertion failure; changed roles compiler check/lint pass
(zero findings, inherited advice only); four external privacy/type probes
refuse. Both new requester/discovery roles plus new archive server binaries
were checked absent the 171 prior significant upstream envelopes, 130 prior
fresh reconnect response envelopes, and 108 complete original BlockMessage
payloads. All 86 prior archive proof/state files stayed unchanged. No
current-state/public-peer authority and no automatic live-sync result.
