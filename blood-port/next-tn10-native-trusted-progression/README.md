# Unified native localhost trusted-history terminal diagnostic 

The live current TN10 candidate cannot authorize a normal trusted-data
request: the genuine current pruning proof and independent consensus
history are missing. Keep the public-capable route restricted to exactly
one proof operation; do not attach field40 or subsequent state requests.

A separate explicitly scoped local configured-genesis diagnostic may use
a genuine fresh official Testnet 10 reference over literal localhost.
Only after the exact 251-level genesis proof succeeds in that same
session, the transport may ask field40 and inspect the actual routed
history and known official refusal. Genesis history is compared to the
already sealed configured local canonical header, not used to manufacture
current history/metadata authority. The existing persisted active source,
generation, candidate, locator, lifecycle and proof-snapshot gates are
reopened and compared after the exchange. Trusted completeness, storage
admission and current authority all remain false. No storage journal
or atomic state transaction is granted for this diagnostic.

The separately verified historical Devnet archive/producer/consumer
and atomic journal tests are different scopes with independently pinned
original transcripts. They cannot be substituted for actual stable TN10
history. They remain separate diagnostic fixtures, not current-proof
sources or proof of public network interoperability.

The actual native integration passed against the independently verified opaque reference-only receipt. Exact wire hashes, independent same-stream observation and current-state refusal were verified on the completed executable. No public endpoint was contacted.

## Native command (controlled reference diagnostic only)

```text
node --offline-acquire PREFIX ROSTER SHA loopback-trusted-diagnostic LOOKAHEAD_PIN LOCATOR SHA PORT --genesis-diagnostic-only
```

The endpoint is fixed to literal 127.0.0.1; PORT is a nonprivileged local
TCP port. The actual native client must prove the exact same-session
configured-genesis proof and official diagnostic refusal. The unified
node rechecks the raw history's route, count, canonical preimage, block
hash and commitment itself. It binds the result to the same local state
generation and exact proof snapshot content. A receipt only means the
local diagnostic was observed; it does not permit a trusted-data method
on the public path. The overlay asserts that the existing public proof
connector, progression command and proof-exchange implementation are
byte-identical to the verified base.
