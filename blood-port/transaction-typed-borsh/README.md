# Typed transaction Borsh

Offline encoder and decoder for one Kaspa transaction. The layout is the Rusty Kaspa v2.3.0 `Transaction` Borsh order at `2607c4629fe3eddad4e957247c6955358fc96e04`, checked with Borsh 1.5.1.

The raw codec stores the compute commit and the optional covenant as their own tags. Transaction version does not choose those tags. `canonical_transaction` is the separate restricted check. It refuses a version above 1, a count commit on a later version, a budget commit on version 0, and a covenant on version 0. It also refuses counts above 1000, an input script above 250000 bytes, an output script above 10000 bytes, a payload above 250000 bytes, and a combined script-plus-payload total above 250000 bytes. Those caps are applied before the decoder copies the declared bytes.

The input count and the output count are the lengths of the typed vectors. The tail is lock time, 20 subnetwork bytes, gas, payload, mass, and 32 cached id bytes. The cached id is stored and is not hashed.

This package does not replace `transaction-codec`, the wallet packages, the script packages, the storage packages, or `transaction-validation`. It does not copy their runtimes. Both adoption gates stay false. There is no live sync, no broadcast, and no key material.

`reference.blood` pins the public v0 fixture and four Borsh 1.5.1 vectors: version 0 with a budget commit, version 1 with a count commit, a present covenant, and an absent covenant. Those bytes use u32 counts. They are not the bincode vector in the Rust test.

```sh
blood check
blood lint
blood test --engine vm
```
