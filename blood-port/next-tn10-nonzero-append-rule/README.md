# Nonzero append admission rule

VM admission rule only, not a disk writer, not score 27, skip-PoW archive fixture, current authority false.

`kaspa.nonzero_append_rule.admit` is the predicate for appending original Custom450 archive row 695 onto the post-26 selected tip row 691. The previous marker must be the 26 child. The pre-26 marker, whose tip is still row 692, is refused. Tips, roots, row counts, the 4/12 diff, highest index, three index operations, and shard numbers 19, 22, 26, 28, 30, 42, 44 must all match. Current authority, notification dispatch, lane-tree writes, sequence authentication, and full header validation stay false. A seven-operation plan is refused even when every other field is exact. An equal-root update is refused.

This package does not write disks, shards, or markers, and it does not import other kaspa packages. The original fixture skips proof of work. This is not current Testnet 10 admission and it does not raise the parity score.
