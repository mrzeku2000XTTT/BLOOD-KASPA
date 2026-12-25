# Actual bounded TN14 MerkleFold digest execution

This is the first actual public hash-processing execution path layered on the
previously verified TN14 PQ preflight, using the same protocol, not a new chain.
Reference: Kaspa v2.3.0-tn14.1 commit
`e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`, specifically
[OpMerkleFold](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/txscript/src/opcodes/mod.rs#L1651).
Stable Testnet 10 and the prior PQ gate remain unchanged.

## Native Blood runtime

`kaspa.tn14_fold.execute(enabled,index,steps,tag,prefix,value,siblings,budget)`
first calls the unchanged `kaspa.tn14_pq.merkle` prefix checker, preserving its
activation, shape and exact opcode-cost checks. It then performs each hash in
Blood using the shipped Blood 0.0.22 library primitives:

- Tag 0: unkeyed BLAKE2b with **32-byte output length**, not BLAKE2b-512 truncated.
- Tag 1: unkeyed BLAKE2s-256.
- Tag 2: BLAKE3-256.
- Tag 3: SHA-256.

The absence of siblings selects chain mode. Nonempty siblings select tree mode.
Every step optionally rewrites the suffix of the prefix with exactly the
upstream big-endian address fields. The current index bit selects sibling
placement. Hash output is truncated to the original value width **each step**,
not only at the end. Zero steps preserve the original value. High shifts use
the upstream semantics (zero after the index width). No cryptographic primitive
is replaced with an approximate digest or fake result.

Return `.Ok(Fold {digest,opcode_units})` means only that this one operation
computed its digest and the preflight's opcode charge fit the supplied budget.
It is **not** a script or transaction acceptance, proof of signature validity,
budget mutation, or verification that the digest commits to a trusted root.
Additional implementation cap: 128 steps, 4,096 prefix bytes and 4,096 sibling
bytes. Exceeding this cap returns `.Err(.LabLimit)`; it does not truncate.
Malformed, disabled, resource-exhausted or primitive-failure cases also fail
closed. Stack decoding/control flow, source-profile authentication, outer
push-byte/resource metering and all unimplemented PQ signature/field opcodes
remain outside this bounded adapter.

## Independent verification method

The offline harness compiles the exact upstream Rust OpMerkleFold body, exact
chain pricing function and constants after checking their full source hash.
Only the surrounding store/stack/budget context is modeled using already
decoded operands; hash calls are served by separate Python standard-library
hashlib algorithms and the independently installed Python blake3 1.0.8
library. A second Python fold computes the full operation independently and
must agree with compiled upstream Rust. The resulting deterministic public
test vectors then run on both actual Blood engines. There are no Python or
Rust calls in the Blood runtime itself.

The synthetic fixtures cover all four hash tags, each per-step prefix rewrite,
both left/right sibling paths, zero steps, exact budget boundaries,
lengths across hash block boundaries, index/address overflow, and up to 128
steps including bits 63 through 65. All input bytes are deterministic;
nothing here is a private key, signature, or live transaction.

Actual receipt: **309/309 differential fixtures**, including 272 digest outputs
(73 BLAKE2b, 63 BLAKE2s, 68 BLAKE3, 68 SHA-256), 1,601 actual successful
hash steps and 37 blocked invalid/disabled/resource cases. All 310 Blood VM
tests and all 310 native tests passed; typecheck and lint clean. The extra
test checks the additional capacity/unsupported execution boundary.

## Reproduce

In a local environment with pinned Blood and native compiler dependencies,
Rust, Python 3 and the separate blake3==1.0.8 oracle package already available:

```sh
python3 verify.py --source /pinned/tn14.1/crypto/txscript/src/opcodes/mod.rs
```

The verifier pins the sibling `tn14-pq-script-lab/pq_gate.blood` by content
hash before staging that unmodified dependency and the test code in a
temporary package. See `verification.txt` for the actual verification run.

This temporary laboratory has no network peer, faucet, mining, keys, signer,
funds, mainnet, remote state writes, or independent TN14 node-admission claim.
Existing Blood 0.0.22 cryptographic implementation is pre-alpha and unaudited.
This proof is a bounded compatibility milestone, not production PQ security.
