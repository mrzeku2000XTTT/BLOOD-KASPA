# Private typed original-roster schedule: targeted typecheck and prior VM regression

This bounded pass uses a NEW private exact source/DB with 70 packages
and 204 source files. It is an implementation proposal, not a native
rooted schedule verification. The prior rooted original-roster native
proof remains independently verified in its own unchanged source/DB.

The private original-only binder re-derives original record order and
amounts from the sealed roster under the exact original Anchor, invokes
the existing pure Devnet sweep scheduler, and checks exact group/stage
geometry, aggregate conservation and the fee ceiling. No public amount
or raw schedule entrypoint. Later numerical outputs are NOT UTXO or
transaction objects. No signing, funds, provisional outputs, network or
production state changes.

Actual targeted check initially found an ownership error: the private
plan attempted to move the read-borrowed sealed roster. The final fixed
source clones the already sealed roster into the plan, with no other
proposed source change. The exact schedule implementation file and new
rooted test source both then passed targeted Blood check.

Two existing pure scheduler VM regression cases passed again in the
same new stage: original row4996 447-value fee arithmetic and original
Devnet/Testnet surcharge + 446/447 boundary. These are **not execution
of the new rooted schedule**. The new actual row5000 test (two source
orders, fee cap, exact numeric stage sums, source-order corruption,
wrong root and no-op controls) remains unrun. Its independent expected
source receipt and generated test source are included to enable later
actual native execution. All new native tests, full regression, lint
and new rooted VM/runtime tests are unrun.

The exact final 204-file source ledger, 8-file overlay and commands
used are provided. The existing exact private 69-package rooted stage
and DB were not altered. Recreate this stage with stage.py followed by
the existing pinned Blood0.0.22 on its own private DB using COMMANDS.json.
The original owner's ordinary 128 cap and generic paths are unchanged.
Peak private allocation <100 MB; no capacity stop, no deletion.
