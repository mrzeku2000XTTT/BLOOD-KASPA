# Native source-bound relay dependency and durable retention diagnostic

An actual native Blood node command integrating the independently checked
relay-orphan scheduler and current-source durable-retention adapter.
Not live orphan insertion, current relay dispatch, native sync or admission.
The project's North Star remains a complete compatible independent
Kaspa implementation. Pinned Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04, Blood 0.0.22.

`--offline-acquire PREFIX ROSTER SHA offline-relay-dependency-review LOOKAHEAD_PIN BUNDLE SHA`
reviews exact source-bound reported candidate pool groups. Input:
KBNDEP01, little-endian u16 group count 1–8, each group little-endian u16
member count 1–129 (target then ordered reported pool), each member u32
length and exact KBNRLY01 five-frame relay capture. Overall 2 MiB cap.
Replay windows and retention times are **declared deterministic diagnostic
clock**, not actual historic or network timing. INV, locator and pool
membership are reconstructed illustrations. The scheduler derives direct
parent order only from actual decoded canonical headers, local known
configured genesis only from actual opaque local authority. Locator
claims cannot supply parent edges/status, and claimed genesis cannot
suppress real missing roots. Source adapter independently rechecks each
exact current archived candidate header/body/txn digest and isolated
status, against actual sealed generation/catalog/lifecycle/local authority
before planning. Unknown current history never becomes accepted state.

The source-bound root review commits exact ordered pool/raw record roster
and independent BFS roots, visited order, candidate ancestors and locally
known body facts. It does not mint authenticated MissingParents, request,
retry, orphan-pool or admission authority. The durable adapter stages
one diagnostic review per group, preserving same View at each stage.
Declared clock starts 10, group i stages 100+100*i; duplicate active
review refuses without mutation; premature expiry at first boundary-1
refuses; exact expiry each group 120100+100*i. Final revision 2*n, active
empty, expired=n, seen=n; no actual block discard or live orphan pool
operation. Real durable diagnostic pair is separate from node data.

Optionally append `retain /tmp/blood-relay-orphan-<safe> --diagnostic-pair-only`
to actually create the bounded diagnostic snapshot/WAL files solely in
an independently created private temporary directory. Prefix/path and
no-symlink root checked, active node prefix not inside. Each append
rechecks actual same source View and exact physical plan. `recover PATH
--diagnostic-pair-only` in a separate native process must rebuild the
exact same plan and re-open the exact pair with same authority scope.
No overwrites on existing pair, wrong/changed source or roster, missing,
truncated or tampered files. The two diagnostic files never authorize
or write current node state. No peer or network effects in this command.

Fixture generator primary positive: actual persisted row19 and pool17,
root16; group row23/pool21 root22, pool unrelated. Independent harness
uses independently re-encoded original canonical source bodies including
two approved disposable archive-copy-only isolated-body additions
(rows18 and20) in differing order, not live validated/admitted blocks.
This produces two distinct actual local diagnostic acquisition generations
with same source/body content, showing shared-root dedup, roster order
difference, exact physical retention and cross-scope refusal. Originals
70 latest/29 old always unchanged.

Existing actual local relay and explicit controlled one-proof-only
public-capable paths unchanged and independently rerun. No new public
operations. See VERIFICATION.md and receipts for actual native results.
