# Versioned daemon intake source seam

BK-GROK-036. Main is 6d33fdb012a9e5b072afd79dcae5670e10d2bc7c.
PR 247 stays frozen at 45966e926c7b5e1b5b709c38bd368b2141527c4d.
PR 175 stays at edffb9cc2e11f7834bc8b24ecd97006ba1e66e79 and is not edited.

The witness stage list has 375 rows. Candidate64 native has 512 rows.
348 hashes match. 20 paths differ and stay on the Candidate64 hash.
7 witness owner files are absent from Candidate64 and are restored here
at the witness-stage hashes. 144 Candidate64 rows have no witness-stage
counterpart, including the normal peer owner files, and stay untouched.

`running_witness_service.blood` lines 12-36 call `running_apply` with
Receive on a matching route. Lines 38-83 require
`--isolated-loopback-witness` and open `127.0.0.1` only.
`running_acquisition.blood` `running_apply` plans, commits, and refreshes
the same epoch. It refuses current admission, active UTXO, authorized
history, and transmission. That is durable evidence, not current admission.

The seven files are not wired into Candidate64 `unified_entry.blood`.
That byte string was not reproduced without the stage chain. No stage,
compiler, launcher, public peer, or current authority was run.
Tests are UNRUN. Runtime is HOLD.
