# TN14 ordinary header: four metadata checks before PoW

This is an offline **preflight**, not a node entrypoint, block validation, or
IBD. On ordinary TN14 version-3 header bytes, the most positive answer is
`ContinueToProofCheck`. The Rust reference checks the declared proof of
work immediately after these four rules. No input here is advanced to
context, admitted, or reported as synchronized.

The addition is staged in the existing Blood **block-validation package**,
so it calls the **original unmodified metadata_rejection implementation**;
it is not a second implementation of those rules. The preflight
requires the actual opaque TN14 profile and validates the independent ID
and 32-byte QuHash field supplied by the caller. It runs the Rust metadata
order: version, future timestamp, direct-parent count and direct-parent
ORIGIN. Only a passing result opens the existing `tn14-header-v3-lab`
receipt. It deliberately does not run that receipt's non-genesis guard
before the metadata rules: on a future-dated header without parents, the
correct first error is the future time. Upper levels are not direct
parents. The exact timestamp limit is inclusive. A host clock incapable
of representing the interval is an adapter error, not a consensus verdict.

The local wrapper rejects malformed wire, out-of-scope data and pin
mismatches before running those ordered metadata checks. It does not prove
that the caller's claims, including the supplied QuHash, belong to a live
UTXO set. On success it decodes the bounded wire twice to reuse the sealed
v3 receipt API without weakening either component; this is not a hot-path
performance optimization. No shared runtime or TN10 source is edited.

## Reproduce

    python3 blood-port/tn14-header-isolation-lab/test.py /path/to/rusty-kaspa-tn14

Requires pinned prerelease `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`,
Linux, Python 3.10+, rustc, protoc and Blood 0.0.22 with native Clang 19.
The compiler oracle uses the four original Rust method bodies, actual call
order and parameter derivation (10 BPS, 16 direct parents, 132 seconds)
with a fixed clock and typed parent adapter. Official protoc creates
ordinary wire fixtures. Both Blood engines compare first-error variants
**and their numeric arguments**. No public network, mining or signing.
