# Nonzero append selected-chain images

Blood encodes the row 695 forward and reverse selected-chain snapshots and the KBBREDO1 objects that advance them from the row 691 maps. This is not a disk writer and not score 27. The seven state-shard objects are not encoded here. The original fixture skips proof of work. There is no current authority.

`generate.py` reads the public Custom450 archive, checks the Python images and objects, and writes `image.blood`. That file sorts the physical keys, writes a `KBP10DB!` snapshot, and wraps one WAL frame. Forward has 236 rows at revision 2 (235 chain entries plus the highest key 234). Reverse has 235 rows. The objects are `13acb9e9…` and `ebcb5691…`.

Regenerate with:

```
python -B generate.py --reference /path/to/rusty-kaspa
```

The archive gzip is not committed here.
