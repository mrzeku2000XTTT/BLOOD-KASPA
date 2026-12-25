# Nonzero append state manifest

Blood encodes the row 695 KBBIDX64 state manifest. A native test writes that manifest into a temp directory and reads it back. Another writes it as `state-manifest-<hash>`, reads it with the nofollow reader, and refuses to publish `reorg-active.marker`. No generation marker is written. The VM refuses those host-effect tests. This is not the append commit and not score 27. The original fixture skips proof of work. There is no current authority.

`generate.py` reads the public Custom450 archive, checks the published revision-0 shard objects against the 26 receipt, and writes `manifest.blood`. The manifest binds revision 2, row 695, 1,172 UTXO rows, parent manifest `2ebb13b4…`, the seven revision-1 shard objects, and the 57 reused revision-0 objects. Its digest is `fa3581e4d54bf30e6ead827c9b0f7a48afb7876b393a5e09b637abfda8bbe0e1`.

Regenerate with:

```
python -B generate.py --reference /path/to/rusty-kaspa
```

The archive gzip is not committed here.
