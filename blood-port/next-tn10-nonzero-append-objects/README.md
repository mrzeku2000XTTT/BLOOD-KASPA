# Nonzero append object pins

VM admission of the encoded object digests only. Not a disk writer, not score 27, skip-PoW archive fixture, current authority false.

`kaspa.nonzero_append_objects.admit` accepts one proposal: parent state manifest `2ebb13b4…`, child state manifest `fa3581e4…`, the seven shard objects in shard order 19, 22, 26, 28, 30, 42, 44, their byte lengths, forward object `13acb9e9…`, reverse object `ebcb5691…`, and 57 reused shards. Encoding the seven-operation walk, or claiming current authority, is refused.

This package does not write disks and does not import other kaspa packages. The digests come from `../next-tn10-nonzero-append-bytes/VERIFICATION.json`. The original fixture skips proof of work. This is not current Testnet 10 admission and it does not raise the parity score.
