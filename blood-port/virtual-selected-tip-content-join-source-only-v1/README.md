# Four-row selected-tip content join

Source-only, UNRUN successor selection for the existing bounded typed VirtualState
lab. Keep all 31 previously pinned staged files unchanged. Add only the two
overlay files in its existing app namespace. No stage, manifest replacement,
runner, new dependency or physical reader is provided.

The join checks the supplied current VirtualState row key 1c01 with the
existing typed decoder, highest singleton 16, forward index key 14||LE64,
and reverse hash key 15||Hash32. It requires exact widths, reciprocal
index/hash bytes and decoded Ghostdag selected parent matching the forward
hash. It cannot establish these rows were actually read from a single
snapshot, or that they represent complete or accepted consensus state.

Four diagnostic tests are defined and UNRUN; the constructed state is only
a codec input, not an original physical row. No runtime, write, migration,
lease, reopen, proof, current-state admission or sync authority is added.
