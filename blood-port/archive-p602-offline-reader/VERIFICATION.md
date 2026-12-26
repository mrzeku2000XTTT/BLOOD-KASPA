# Verified source and actual cold native processes

- Compiler Blood 0.0.22; native release binary SHA-256
  `f0194a6af5170ff782c40a0fccdc89df106966cc5bf7ddac3fbd0c5b73a03cd0`
  (not included). Exact staged 389-file ledger
  `82b42d25e41e1d4ba75cd70084c3176e5bd8369cdcf4dbe2a1033f648d2d360d`;
  strict restored ledger byte-identical after compiler privacy tests.
- Compiler check passed; new CLI, pure proof join and storage packages lint
  zero. New bounded row-diff/inverse unit control passes VM 1/1 and native 1/1.
  Seven actual cross-package compiler denials: sealed replay evidence read
  and construction, sealed Reader read (external and same namespace),
  private physical page issuer (external and same namespace), and forbidden
  current authority construction.
- **24 fresh native offline process tests** (7 positive, 17 negative) in
  142.592 seconds, in an isolated network namespace without external routes.
  Native CLI replays the exact previously observed 333 application messages;
  it does not claim a new live transfer or use a generated positive response.
- 50 successful typed queries, including every canonical stored row of all
  three genuine archived checkpoints: 987, 1096, 987. Independent Python
  physical redo/image decoder and MuHash oracle match every root, sequence,
  checkpoint, length-prefixed row digest and per-shard image digest. Native
  derives six removals/115 additions forward and the exact inverse. Entire
  canonical revision0/revision2 preimage arrays match with distinct manifests.
- Cold repeat, historical high/low, active high 35-file copy and valid
  20-file partial-stage copy verified. Unpublished redo does not select state.
- Negative cases: stale active request, wrong active/request/typed checkpoint
  pins, stale genuine pointer, unavailable unpublished revision, corrupt
  active shard, missing historical shard, historical manifest corruption,
  symlink active pointer, same-byte symlink shard, modified actual capture,
  wrong mandatory local history, late invalid page, trailing query byte,
  overbound page limit and explicit current flag. All refused with no partial
  JSON output. Every original 52-file actual store and all tested private
  copies and inputs unchanged byte-for-byte.
- `PROVENANCE-VERIFICATION.json` independently cross-checks all 52 actual file
  SHA-256s with three previously recorded native333 processes in the prior
  scope5 runtime receipt: inverse, cold inverse and idempotent inverse.
  This is not a generated positive store.

Current admission/state write and spendability flags are false. No claim of
network sync, physical pruning, production database recovery or historical
selected-chain inverse adoption beyond the explicit archive-only control.
