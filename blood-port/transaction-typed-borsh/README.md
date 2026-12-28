# Typed transaction Borsh

Offline encoder and decoder for one Kaspa transaction. The layout is the Rusty Kaspa v2.3.0 `Transaction` Borsh order at `2607c4629fe3eddad4e957247c6955358fc96e04`, using the reviewed field order from the outpoint, script key, covenant, input, output, tail, version-commit, and commit-byte slices.

The input count and the output count are the lengths of the typed vectors. Version 0 writes commit tag 0 and one count byte. Every version greater than or equal to 1 writes commit tag 1 and a little-endian u16 budget. The tail is lock time, 20 subnetwork bytes, gas, payload, mass, and 32 cached id bytes. The cached id is stored and is not hashed.

This package does not replace `transaction-codec`, the wallet packages, the script packages, or the storage packages. It does not copy their runtimes. Both adoption gates stay false. There is no live sync, no broadcast, and no key material.

`reference.blood` pins the public v0 fixture from `consensus/core/src/tx.rs`. The bytes use u32 counts and the version 0 commit tag. They are not the bincode vector in that Rust test.

```sh
blood check
blood lint
blood test --engine vm
```
