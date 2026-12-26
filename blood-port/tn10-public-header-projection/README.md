# Public header projection preflight

Blood 0.0.22 package `kaspa_public_header_projection`. It parses a bounded text document of a public header projection and hashes that exact parent vector with the existing `kaspa_header_parser` (`kaspa.header` and `kaspa.hash`). It does not copy the hasher. A caller cannot pass a boolean result. Missing parent levels are never added.

The document is one line:

`KHPV1|claimed=<64 lowercase hex>|version=<u16>|levels=<n>|L=<count>:<64hex>,...|merkle=<64>|accepted=<64>|utxo=<64>|timestamp=<u64>|bits=<u32>|nonce=<u64>|daa=<u64>|blue=<u64>|work=<even lowercase hex, no leading zero byte>|pruning=<64>|`

Limits are 524288 bytes, 255 levels, 512 parents in one level, and 4096 parents total. The field scan stops at 269 starts, the maximum valid roster, before any hash is decoded. Each next parent hash is refused when `seen` reaches the declared count or the running total reaches 4096. A declared count above 512 is `Bounds` before that hash text is read. `Match` means the supplied vector's canonical BlockHash equals `claimed`. `Mismatch` means it does not. Both reports set `parents_inferred` false and `higher_levels_added` 0. `current_adoption_allowed` is false: this input has no proof, SMT, selected tip, or local defender.

## Evidence

PR5 point `640d362f…` and parent `1d2aa58b…` are one-level projections. Independent BLAKE2b-256("BlockHash") recomputes `c40a62c0…` and `e6e444b9…`. The PR5 61-level control `395c91a2…` and the archived corpus header `8fd74661…` match. Wrong id, bad hex, level shape, truncation, duplicate parent, malformed keys, a dropped level, uppercase hex, leading-zero work, and bound overflows are refused. `SEARCH.json` records the documented REST source read. No failed PR5 endpoint was requested again, and no peer or current virtual state was queried. The canonical target and parent headers are still absent.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

`python verify.py --engine vm`

Native release needs the existing Visual C++ x64 environment and Clang on `BLOOD_CC`. Then:

`python verify.py --engine native`

`verify.py` stages a temporary workspace, copies `blood-port/header-parser` source bytes unchanged, and runs check, lint, and tests there. Do not treat a match of some other header as current adoption.
