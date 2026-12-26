# Final verification

Pinned Blood 0.0.22 native release with Clang 19:

- Actual compiler check passed; shards and durable entry lint 0 findings.
- Scope3 manifest validation test VM 1/1 and native release 1/1.
- Five external package compiler denials: private Range witness, private
  Proof report, forged current-authority literal, private shard seal, private
  low-level stage.
- Real observed archived transport receipt SHA
  `3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502`,
  packed actual raw 139-frame transcript SHA
  `bd151aa50759b29af5e7bc612bcc86d8e58b7b0a775d2a133758edad5ba761fa`.
  Verified all 115 complete incoming body envelopes do not occur in the
  native executable in raw or hexadecimal representation.
- Actual previous full-replay proof identity
  `d6a46ffcedf0daf70111c2dfdaaff28a717d0bb9dad79360ba9cc580a6679182`
  checked on every successful journal subprocess; local and transcript inputs
  never changed.
- Independent Python original selected-coinbase/ordinary rows, MuHash,
  all canonical exact physical image bytes, checksums, WAL frames and
  manifest SHA comparisons. Actual full native harness passed **23** cases
  in about 31 seconds after the compile. At final revision2, **52** exact
  files, all prior immutable bytes retained.
- Actual fresh process SIGKILL (-9) after writing exactly two stable redo
  shards, before any new manifest/active pointer publication (old generation0
  pointer and 20 files exact). Separate fresh process reopened 198-row
  original state, rejected staged high as active, completed remaining
  immutable writes, then independently reopened 422-row original state.
- Actual inverse commits/reopens original 198-row state at distinct revision2;
  all exact prior redo objects retained; prior seed/forward plans refused.
- Wrong observed transcript or local pin, unsupported current-mode flag,
  wrong original generation, stale inverse/forward, corrupt active redo,
  missing redo and corrupt active pointer all fail without mutation.
- Original endpoints exact:

  - 206: root `1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`,
    sequence `50524b2ef3e631876d0e5a80d3071c58c96d43174affc86b697314f816255f31`.
  - 320: root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`,
    sequence `3e49d1335e17301a0e36d3400a1818b18920f9664f0fe11950a0d7381094067d`.

Machine receipt `VERIFICATION.json` contains all exact generation, proof
and canonical state commitments, per-shard image digests, complete individual
case results and final immutable file hash map. Release binary SHA
`55193f31397300c4fb3cb2e59ea70b3f57351b80cbfec59603b8e75a08ad0367`.
There are no current-network writes or admission, no claim of full current
state synchronization, no claim of physical pruning, and no evidence of
power-failure atomicity during an actual pointer write. This is an exact
archived net-state transfer with controlled process-boundary durability.
