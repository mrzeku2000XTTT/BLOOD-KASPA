# Versioned configured DAA stage

This is an opt-in ledger on top of the verified idle stage in `tn10-configured-native-idle-rpc`. It does not replace that package, the historical `tn10-native-loopback-node` generator, or any frozen receipt.

The base manifest is `FINAL-STAGE-SHA256.txt`, ledger `c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46`, including the four idle overlays. Two staged paths change:

- `rpc-lab/protocol.blood` becomes the opt-in successor protocol at `tn10-daa-rpc-successor/app/protocol.blood`, `a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b`. The canonical loopback file stays `e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee`.
- `rpc-lab/package.blood` keeps `.Fs` and `kaspa_txcodec`, and adds a direct `kaspa_coinbase_reward` dependency. Its digest is `f3b990145795ab391b256da8651e5c20399405d95aabcead2917552917463665`.

473 prior digests stay. The composed ledger is `38fa77375ddd04838fba647f9938d986eb2f6f848df16ecf5eeef8480fa597ee`.

The idle pre-peer gate still accepts only fields 1016 and 1094. Field 1096 stays unsupported on that path. This directory does not edit the overlay. The active configured listener, v10/v11 socket run, and the seven listener guards were not executed for this ledger.

```sh
python3 derive_stage.py
```

The command checks the committed successor bytes. It does not write into the idle package or the historical stage.
