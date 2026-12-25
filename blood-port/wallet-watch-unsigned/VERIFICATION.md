# Verification receipt

Blood 0.0.22, pinned Kaspa v2.3.0 reference files, offline. Actual execution receipts are `verification.log`, `live-verification.log`, and `external-visibility-probe.log`.

- Isolated source workspace: `blood check` success; `blood lint wallet-plan`: zero findings; VM 3/3; release-native 7/7; release CLI built successfully. The seven native tests include the three VM-capable tests, three genuine archive selection vectors, and a real SDK-default ascending bounded refusal with fee and priority mutation controls.
- Separate child-process smoke: 33 actual invocations (29 planner invocations, two actual archive fixture writer invocations and two prior native node fixture lifecycle invocations). The planner is built from this exact source; the two companion binaries were the prior independently verified source-built CLI and public archival provisioner. All archive drafts were checked against independently encoded original canonical and RPC unsigned bytes and had empty signature scripts. Repeated plans produced identical output. Read-only attempts and success paths did not change any files. Current genesis-only and partial evidence intentionally returned no balance/draft. Signing/broadcast command attempts refused.
- Full consolidated `test.sh` is provided to reproduce the same stages from a fresh checkout; its shell syntax was checked, and the listed execution ran the isolated source compiler/test stage, native child-process smoke against independently source-built fixture companions, and external privacy stage separately. The one-command consolidated launcher was not rerun as a redundant heavy build in this work session.

## Original archive boundary and exact signed-size estimates

| Public reference row | Authenticated UTXO rows | Eligible watched inputs | Watched SDK display mature sompi | Eligible sompi |
|---|---:|---:|---:|---:|
| 4996 | 6816 | 6609 | 214939999999913 | 210451999999811 |
| 5000 | 6820 | 6611 | 214851999999911 | 210539999999813 |

Row 4996 root `fcfeb969ba93937e274927a1a82a2b2e6b745c16e1f34bd2b9cee8e4c8803f48`; row 5000 root `d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36`. These are original public Custom archive accepted-past roots, not user holdings. All three test plans had exactly two genuine eligible UTXOs, recipient 70,000,000,000 sompi and explicit fee 1,000,000 sompi. Largest-first on either row used total 88,000,000,004 and change 17,999,000,004. Priority-first row 5000 used 88,000,000,003 and change 17,999,000,003. All three estimates: 434 signed-size bytes, compute mass 3154, transient mass 1736, minimum-relay heuristic 315400 sompi, actual archived storage 0, SDK diagnostic storage 25. Exact selected outpoints and canonical/hash bytes are in `fixture-manifest.json`.

The same first 128 genuine eligible outputs in smallest ascending order total only 220,092 sompi at row 5000: bounded selection explicitly returns insufficient selection capacity, rather than inventing inputs or claiming compound SDK support. The pinned SDK generator's equal-fee storage-mass example is independently evaluated at 316 estimated bytes, compute mass 2036, transient 1264, heuristic fee 203600 for both cases, and diagnostic storage mass 3000 versus 10111. Native arithmetic matches these values; the actual Rust SDK executable was not used to generate the new custom transactions.

## External privacy

Four independent external-package `blood check` attempts were refused by the actual compiler: forged `Watch` literal (`privacy_violation`); reading `Eligible.total` and `Plan.fee` (`sealed_field_read`); calling the private generated archive fixture issuer (`unbound_name`). No probe was executed. The implemented APIs provide copied public diagnostics, never an authorization token issuer bypass.
