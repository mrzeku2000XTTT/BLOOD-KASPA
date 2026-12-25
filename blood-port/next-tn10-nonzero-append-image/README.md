# Nonzero append selected-chain images

Blood encodes the row 695 forward and reverse selected-chain snapshots. This is not a disk writer, not a KBBREDO1 object, and not score 27. The original fixture skips proof of work. There is no current authority.

`generate.py` reads the public Custom450 archive, checks the Python images against `0121b753…` and `526ef25b…`, and writes `image.blood`. That file sorts the physical keys, writes a `KBP10DB!` snapshot at revision 2, and checks SHA-256. Forward has 236 rows (235 chain entries plus the highest key 234). Reverse has 235 rows.

Regenerate with:

```
python -B generate.py --reference /path/to/rusty-kaspa
```

The archive gzip is not committed here.
