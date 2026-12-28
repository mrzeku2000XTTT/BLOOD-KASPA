# Sealed selected-path evidence

BK-GROK-019-R1, source only. External pin, digest, genesis, and anchor bytes cannot mint a selected path. `refuse_unowned_dag` returns missing evidence. A count above 222, or an id whose length is not 32, is refused before any id is cloned.

`project_owner_dag` reads `kaspa.archiveindex.get_chain_state`. The pin, path ids, tip hash, and path digest come from that read session. A different pin is stale and returns no ids. The path is returned only when the session digest matches `KBAPATH1` over those ids and the last id is the session tip. Mergeset and antipast queries stay missing evidence. `current_authority` is false.

This is not GetBlocks and not `qblocks`. The sealed index and the GetBlock lease were not edited. Named tests cover unowned recomputed inputs, a wrong genesis, a wrong anchor, and over-bound lengths. They do not open a sealed archive. No compiler, VM, or native run is claimed.
