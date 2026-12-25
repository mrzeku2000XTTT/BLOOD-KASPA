# Nonzero append selected-chain images

Blood encodes the row 695 forward and reverse selected-chain snapshots, their KBBREDO1 objects, the seven changed state-shard objects, and the fifty-seven unchanged revision-0 shard objects. One native test writes the two map objects and seven changed shards into a temp directory and reads them back. Another writes all 64 shard objects into one temp directory and checks SHA-256 and length against the `child_shards()` entries. A third writes both map objects, all 64 shard objects, the row 691 manifest, and the row 695 manifest into one temp directory under `reorg-forward-`, `reorg-reverse-`, `state-shard-`, and `state-manifest-`, reads them with the nofollow reader, and refuses to publish `reorg-active.marker`. A VM test checks that the child manifest names the parent manifest as its previous field and that each shard descriptor matches the object Blood stages. No generation marker is written. The VM refuses those host-effect tests. This is not the append commit and not score 27. The original fixture skips proof of work. There is no current authority.

`generate.py` reads the public Custom450 archive, checks the Python images and objects, and writes `image.blood`. That file sorts the physical keys, writes a `KBP10DB!` snapshot, and wraps one WAL frame. Forward has 236 rows at revision 2 (235 chain entries plus the highest key 234). Reverse has 235 rows. The objects are `13acb9e9…` and `ebcb5691…`.

Regenerate with:

```
python -B generate.py --reference /path/to/rusty-kaspa
python -B generate_shards.py --reference /path/to/rusty-kaspa
python -B generate_unchanged.py --reference /path/to/rusty-kaspa
python -B generate_manifests.py --reference /path/to/rusty-kaspa
```

`generate_manifests.py` writes `manifests.blood`. It rebuilds the row 691 manifest `2ebb13b4…` and the row 695 manifest `fa3581e4…` from the archive and refuses to write the file if either digest differs.

`generate_shards.py` writes `shards.blood` for shards 19, 22, 26, 28, 30, 42, and 44. Each object advances that shard from revision 0 to revision 1 and matches the byte-oracle digest.

`generate_unchanged.py` writes `unchanged.blood` for the other fifty-seven shards. Each object is `bundle(rows, rows, 0, 0)` on the row 691 UTXO set. Its digest and length are checked against `child_shards()` in `../next-tn10-nonzero-append-manifest/manifest.blood` before that file is written.

The archive gzip is not committed here.
