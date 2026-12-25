# Nonzero append byte oracle

Python byte oracle only. It does not run Blood, write a data directory, or raise the parity score. The original Custom450 fixture skips proof of work. There is no current authority.

`verify_bytes.py` rebuilds the published post-26 state from the archive rows. All 64 revision-0 shard objects match `independent-reorg-receipt.json`, and both selected-chain map objects match the published forward and reverse hashes. The state manifests are the published pair `d532b50d…` then `2ebb13b4…`.

From that store, original row 695 changes seven shards and reuses 57. The child state manifest is `fa3581e4d54bf30e6ead827c9b0f7a48afb7876b393a5e09b637abfda8bbe0e1`. The forward map object is `13acb9e9…` (33,498 bytes, one remove and two adds). The reverse map object is `ebcb5691…` (33,393 bytes, one add). The seven-operation walk from row 692 is not encoded. Row 692 stays at selected index 233.

Regenerate with:

```
python -B verify_bytes.py --reference /path/to/rusty-kaspa
```

The archive gzip is the public Custom450 fixture and is not committed here.
