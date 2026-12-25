# Actual block isolation in bloodkaspad

The executable composes the ported header and body isolation rule sets in Blood.
The workspace's implementation-only copies of the three modules are byte-identical
to the standalone packages: `block-header` (block-validation), `block-body`
(block-body-validation) and `tx-validation` (transaction-validation).

```sh
blood build kaspa.nodecli.main -o bloodkaspad
./bloodkaspad validate-header-isolation <now-ms> <hex-preimage> <claimed-hash>
./bloodkaspad validate-body-isolation < body-line.txt
python3 ../cli-replay/smoke_isolation.py ./bloodkaspad
```

The body line is a 32-byte root followed by one to 128 canonical full transaction
preimages, all hex separated by spaces. The header command checks canonical identity,
declared-target proof, and bounded pinned TN10 isolation rules against a caller-
supplied time. Body isolation checks coinbase position, actual Merkle commitment,
transaction isolation, mass limits, lane/gas limits, duplicates and chained outpoints
for the supported bounded parser subset. These are separate commands, not a claim
of validated header/body association, context, verified required difficulty, scripts,
UTXO transition, or consensus admission. No live P2P or network access.

Private integrated workspace: 332/332 VM and native, zero lint. Native executable
checks: five public TN10 archived header cases (exact levels), future and identity
rejections, five historical Go corpus body cases, five wrong-root rejections and
empty-body rejection. Public snapshot excludes one private receipt case; independent
public core rerun pending for these new commands.
