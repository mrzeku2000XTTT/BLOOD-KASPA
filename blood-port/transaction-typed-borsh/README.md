# Typed transaction Borsh

Offline encoder and decoder for one Kaspa transaction. The layout is the Rusty Kaspa v2.3.0 `Transaction` Borsh order at `2607c4629fe3eddad4e957247c6955358fc96e04`. The pinned crates are `borsh` 1.8.1 checksum `553c5d846a6ba5150c65e3b1b8ec073bcf1abc20f9b7220de384a4443ea4e20a` and `borsh-derive` 1.8.1 checksum `12cdfe656708a01f89b451a7d36466e6fe6c414de0aa18fc54f864f6f9ca9f56`. The byte check uses a source-derived adapter with those crates. It does not compile the original workspace `Transaction` type.

The raw codec stores the compute commit and the optional covenant as their own tags. Transaction version does not choose those tags. `canonical_transaction` is the separate restricted check. Unknown versions are refused before the commit-variant check, so version 65535 with a count commit is an unknown version. It also refuses a count commit on version 1, a budget commit on version 0, a covenant on version 0, and fixed widths other than 32, 20, and 32 for the id, subnetwork, and cached id. The decoder's application caps run before it copies declared input bytes: 1000 inputs, an input script above 250000 bytes, a serialized input section above 301000 bytes, and a combined script total above 250000 bytes. The whole encoded buffer is refused before any copy when its length is above 350090 bytes, which is 90 plus 1000 times 51 plus 1000 times 49 plus 250000. A buffer of that exact length still decodes when the transaction is otherwise in bounds. These caps are application preflight limits, not consensus limits.

The input count and the output count are the lengths of the typed vectors. The tail is lock time, 20 subnetwork bytes, gas, payload, mass, and 32 cached id bytes. The cached id is stored and is not hashed.

This package does not replace `transaction-codec`, the wallet packages, the script packages, the storage packages, or `transaction-validation`. It does not copy their runtimes. Both adoption gates stay false. There is no live sync, no broadcast, and no key material.

`reference.blood` pins the public v0 fixture and four vectors from the 1.8.1 source-derived adapter: version 0 with a budget commit, version 1 with a count commit, a present covenant, and an absent covenant. Those bytes use u32 counts. The adapter source, lock, toolchain, source-span map, and five-vector receipt are in `adapter/`. It does not compile the original workspace `Transaction` type. The bincode vector in the Rust test is a separate serializer.

```sh
blood check
blood lint
blood test --engine vm
```
