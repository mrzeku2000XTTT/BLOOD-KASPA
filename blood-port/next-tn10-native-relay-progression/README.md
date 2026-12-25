# Native TN10 relay/orphan-locator diagnostics

A further bounded native Blood node integration, stable pinned Rusty Kaspa
v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04, Blood 0.0.22. This is
**not ordinary live relay, orphan insertion, IBD advancement, or current
state admission**. The true independent full-node goal remains open.

## Actual reference relay

`--offline-acquire PREFIX ROSTER SHA loopback-relay-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only`

Use the existing exact recovered postbody current source guard and the
same explicit literal-localhost reference connection. Verify the actual
ordinary configured-genesis locator/range, full and split body, then one
known-genesis diagnostic RequestRelayBlocks (field10, route400) and exact
Block (field2, response400). Independently validate exact configured
genesis canonical header, transaction ID/full hash/Merkle and byte identity
against prior full/split and previous genuine original relay capture.

An ordinary unsolicited INV of an already authenticated local genesis
would skip the relay body. Verify this locally using an explicitly
constructed **unsent** hypothetical INV and genuine opaque local status
and test the local known-genesis orphan-locator refusal with an unsent
diagnostic request. No actual INV or locator was sent to the reference,
and no current MissingParents/orphan/IBD authority follows. Reopen current
source/gen/catalog/lifecycle/candidate identity after actual transfer;
stale scope refuses before reporting. The earlier current IBD completion
gate remains blocked.

## Reconstructed current-source relay/orphan locator

`--offline-acquire PREFIX ROSTER SHA offline-relay-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA`

Pinned bounded `KBNRLY01` file contains exactly five directed app envelopes:
illustrative INV14, RequestRelayBlocks10, Block2 reconstructed from exact
original persisted target23 canonical header and isolated body, illustrative
RequestBlockLocator46 (same route, TN10 limit9) and BlockLocator5. The
fixture generator independently uses the original pinned protobuf schema,
prior canonical body fixture generator and exact archive inputs. Recheck
fixed-PoW header, original durable isolated body digest, root, ordered tx
IDs/full hashes, same source/current target, actual unknown local status
and current write barriers. All locator claim hashes must be visible in
the exact source or the locally authenticated configured genesis. Even
a claimed genesis shows only the local body witness; not peer ancestry,
MissingParents, current relay authorization or orphan eligibility.
No network operation. Malformed, mismatched, incomplete, stale,
outside-source and adversarial claims fail closed.

The original relay parser source is pinned exact. The integrated manifest
only grants the existing transitive dependency Fs ceilings, since the
unified local authority/checkpoint packages have them; relay production
methods remain pure. The native-client/source-guard methods are unchanged.
Existing public capable command remains one proof operation, not used on
actual public destinations. No fixture response arrays are linked into
the runtime.

See VERIFICATION.md and verified receipts for exact new native and
independent real/reference/source-bound QA; these are diagnostic gates,
not a full current sync proof.
