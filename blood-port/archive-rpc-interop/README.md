# Independent archival RPC checks

The existing GetBlock and DAA demos use a Blood client and a Blood server.
This test uses Python gRPC and the pinned Rusty Kaspa protobuf descriptors
against each unmodified native Blood server on a separate ephemeral loopback port.
It tests interoperability with this client. It does not run a Rust node or
enable public peers, current admission or live sync.

## Inputs

| Source | Pinned revision | Used for |
| --- | --- | --- |
| [PR #9](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/9) | `5d3f91220b5426b71ba4f757090c244ec0cd53e3` | Two archival GetBlock headers, adapter, parser, transport and service |
| [PR #10](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/10) | `04910cd817902e16da3c85b4a87c9100656bd040` | Archival DAA service and transport |
| [Rusty Kaspa v2.3.0](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04) | `2607c4629fe3eddad4e957247c6955358fc96e04` | RPC schemas and 16 historical mainnet samples |

The two PR commits must be present in this Git repository. This keeps
the tests reproducible before either PR merges. A shallow export alone
will not work. No other PR scripts run. The Python runner extracts the
committed source into temporary directories and compiles both services
with Blood offline. It checks SHA-256 for the two reference schemas and
the Rust source file containing the sample table before building.

## Reproduce

Use Python 3.12, Git, protoc, Blood 0.0.22 and a native Clang toolchain.
Prepare a Python environment with the dependencies in `requirements.txt`.
Run from this directory. The fetch commands are setup only, and can be
skipped when both objects are available. Use an LF checkout for the reference.

```sh
git fetch origin refs/pull/9/head refs/pull/10/head
git cat-file -e '5d3f91220b5426b71ba4f757090c244ec0cd53e3^{commit}'
git cat-file -e '04910cd817902e16da3c85b4a87c9100656bd040^{commit}'
python3 -m pip install -r requirements.txt
python3 -B verify.py --reference /absolute/path/to/rusty-kaspa --repeat 25
```

The default is one round. Each round starts four processes, opens 16
streams and compares 80 replies. A failure stops the run. Client retries
and HTTP proxies are disabled. Each request with an expected reply must
receive it before the next request or the client's half-close. After closing
each channel, the client waits for the server to signal connection closure.

## What a pass covers

* Every reply is decoded and compared with the expected message and its
  deterministic serialization, including its request ID. This byte comparison
  is stricter than general protobuf semantic equivalence.
* GetBlock compares all header fields and 61 ordered parent levels per record
  against the adapter's JSON fixtures. The other four requests check the two
  incomplete records, a missing ID and a request for transactions. This checks
  projection of the supplied archive, not independent chain authentication.
* DAA checks empty input, all 16 original points, a reversed and repeated
  32-score query, out-of-order scores, interpolation around every nonzero
  sample, extrapolation, saturation and the 33-score application error. The
  expected timestamps use per-score binary search. They describe the
  archived sample set only.
* Each server must return INVALID_ARGUMENT for a truncated varint and
  empty stream, UNIMPLEMENTED for an unsupported request or wrong method,
  and RESOURCE_EXHAUSTED on call 17 after exactly 16 replies. The next
  connection must successfully serve an application error and a valid reply.
  All four connections per process must close and the process must exit zero.

## Remaining transport question

During exploratory rapid restarts, the client intermittently received
UNAVAILABLE while establishing a connection, including once after a close
marker check was added. The cause is unresolved. Preserve the first error,
round, service and scenario if it recurs. Passing runs do not establish
long-running connection reliability or concurrency support.
