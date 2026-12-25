# Nonzero append selected-chain images

Blood encodes the row 695 forward and reverse selected-chain snapshots, their KBBREDO1 objects, and the seven changed state-shard objects. A native test writes those nine objects into a temp directory and reads them back. The VM refuses that host-effect test. This is not the append commit and not score 27. The original fixture skips proof of work. There is no current authority.

`generate.py` reads the public Custom450 archive, checks the Python images and objects, and writes `image.blood`. That file sorts the physical keys, writes a `KBP10DB!` snapshot, and wraps one WAL frame. Forward has 236 rows at revision 2 (235 chain entries plus the highest key 234). Reverse has 235 rows. The objects are `13acb9e9…` and `ebcb5691…`.

Regenerate with:

```
python -B generate.py --reference /path/to/rusty-kaspa
python -B generate_shards.py --reference /path/to/rusty-kaspa
```

`generate_shards.py` writes `shards.blood` for shards 19, 22, 26, 28, 30, 42, and 44. Each object advances that shard from revision 0 to revision 1 and matches the byte-oracle digest. Fifty-seven shards stay the published revision-0 objects.

The archive gzip is not committed here.
