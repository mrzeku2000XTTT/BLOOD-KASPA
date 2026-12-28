# Sealed selected-path evidence

Source-only accessor for BK-GROK-019. It does not implement GetBlocks, `qblocks`, or a mergeset walk.

The sealed chain index stores one selected-parent row and a SHA-256 path digest over `KBAPATH1`, a 4-byte little-endian count, and the 32-byte ids in that order. This package checks that digest and returns those ids only when the record is verified and the bound pin matches. It does not sort by blue work.

Mergeset and antipast lists are not present on that owner. Both queries return missing evidence and no ids. A different pin is a stale sibling refusal. Unverified input does not emit order. `current_authority` is false.

The named tests use synthetic 32-byte ids, not Custom450 archive hashes. No compiler, VM, or native run is claimed. GetBlock 1025/1026 and the physical lease are untouched.
