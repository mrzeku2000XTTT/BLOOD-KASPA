# TN10 joined commit regression: valid-shaped wrong UTXO state is refused

This is a **regression harness only** for the existing native joined
`tx-commit-review` and independent `commit-prepare` commands. No new
native build, protocol implementation or write path. It operates on a
throw-away copy of the prior immutable, 70-file offline capture24 store,
not a user's actual node. The original source and retained store are
hash-checked before and after the test.

## Distinct authority-negative cases

The two independently canonicalized real captured ordinary TN10 candidate
headers, `412496c3…` and `6d957179…`, have different accepted-past UTXO
commitments, different body roots and exact body digests, and distinct
joined unresolved-input pins. Their immutable catalog, generation and
lifecycle are the same. The standalone and joined commands must report
the same root/digest/authority blockers and the same exact empty-genesis
staging projection. Both remain refused for ordinary state admission.

The independent harness constructs two **valid-shaped, correctly CRC'd,
revision-zero laboratory projections, each with an internally anchored
WAL**. This is not the earlier corrupt-CRC or stale-generation test:

1. The first replaces the empty local UTXO projection with one additional
   physical record representing the first output of the first real
   candidate's own observed coinbase. The transaction's original
   full-hash and ID association are checked against the pinned body
   source. Key/value bytes use the existing documented standalone
   UTXO codec layouts, no covenant. The hypothetical DAA field is the
   observed candidate's declared DAA; this is **deliberately not a
   validated accepted-past UTXO record**. The predecessor's declared
   commitment is not the candidate's own body. Using the previous
   SHA-pinned independent public MuHash oracle's pure functions (no
   fixture-writing code), this one-row mathematical root is
   `74077e980ceb176eae788a6cf381b619984ef076c6ce776f10073f8a70fdf9c9`,
   different from configured genesis and both candidate declarations.
   Neither candidate's commit-prepare accepts it.
2. The second uses another actual candidate ID instead of configured
   genesis in the selected-chain index/reverse map and marker, while
   leaving the physical image empty of UTXOs. The foreign tip is not
   authenticated history. The standalone commit gate refuses this too.
3. The joined command is intentionally candidate-ID only. Supplying the
   other real candidate's declared UTXO root as an extra override must
   be refused, rather than accepting a caller assertion.

Both original joined reports are recomputed after these refusals and
must be exactly unchanged. **Every** test process hashes all copied
native/projection files before and after; no write or plan is allowed.

## Reproduce

Use the existing combined native executable from the reviewed DAG/proof/
transaction/commit integration, and the exact previous independently
verified capture24 fixture store and hydrated public sources:

```sh
python3 -B verify.py   /path/to/combined-native-executable   /path/to/pinned-hydrated-source   /path/to/verified-capture24-store   --receipt /path/to/new-verification-receipt.json
```

The verification pins the exact public capture24 manifest, header archive,
body archive and the prior independent mathematical MuHash oracle. It
does not execute any new Rust/Blood compiler or external service. The
existing pinned Blood gates and prior compiled/parity tests remain the
runtime reference. VERIFIED.json is the actual observed result against
release executable SHA-256
`dc9b1deb0eaf8ef1997bcae5582aeb752bc1dccad6e11c46db456216033ad68d`:
10 native process checks, all 10 unchanged state snapshots, two
independently cross-checked reports and three correctly shaped but
authority-invalid projection requests refused. The extra override
argument is rejected. No current plan or state write. Candidate 412496c3…
remains MissingParent; 6d957179… remains MissingSelected.

This demonstrates current refusal cannot be bypassed by substituting
valid-shaped local state data. It does not authenticate a real current
UTXO set, change consensus, or demonstrate public network sync.
