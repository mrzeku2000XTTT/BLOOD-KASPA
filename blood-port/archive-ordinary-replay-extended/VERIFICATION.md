# Verification receipt

Pinned original Rusty Kaspa 2.3.0 commit:
`2607c4629fe3eddad4e957247c6955358fc96e04`. Original custom archive SHA-256:
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.

Nine actual archived child rows, complete original 221-row prefix. Counts are
per accepting POV (18 acceptance occurrences, not 18 distinct newly created
transactions across the DAG). The signed source bodies are the original
archived witnesses; their verified script/fee data is taken from native
historical adapter results rather than caller claims.

| Row | Selected parent | Ordered merged sources | Accepted ordinary | Accepted fees | Accepted-past UTXOs | UTXO root prefix | Seq commit prefix |
|---|---|---|---:|---:|---:|---|---|
| 213 | 211 | 211,207,208,210,209 | 0 | 0 | 206 | 7007a9adf4fc | 003c631df636 |
| 214 | 212 | 212,211 | 1 | 1 | 211 | 147704e523eb | 48819e63d44c |
| 215 | 213 | 213,212 | 2 | 2 | 213 | 27c1e8f6c618 | bde984105da5 |
| 216 | 214 | 214,213 | 2 | 2 | 215 | e4a8ea3d6a21 | 1f513ff9e462 |
| 217 | 214 | 214,213 | 2 | 2 | 215 | e4a8ea3d6a21 | 1f513ff9e462 |
| 218 | 214 | 214,213 | 2 | 2 | 215 | e4a8ea3d6a21 | 1f513ff9e462 |
| 219 | 215 | 215,214 | 2 | 3 | 217 | 9d3341282c8d | 02bdb777e74f |
| 220 | 215 | 215,214 | 2 | 3 | 217 | 9d3341282c8d | 02bdb777e74f |
| 221 | 220 | 220,216,217,218,219 | 5 | 7 | 224 | c07c545a01c7 | f32230e3a810 |

Zero actual archived declines on this prefix. Nine child own signed
ordinary-body witnesses validated but **not** admitted into the corresponding
child's own accepted-past commitment. Repeated branch commitments at
216/217/218 and 219/220 are expected despite distinct block identities.

Row 221 exact independently reproduced values:
- UTXO root: `c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59`
- Sequence commitment: `f32230e3a81088aa41e6c84dd6089ee3dcc8b53f21f6d57314e41217c83312de`
- Coinbases' lane tip: `4fb88ec90b8d9971ee76ee32d605ad4fdea852d0a50f2aab357961e9560e0deb`
- Native lane tip: `bb2bce299845614000c2acf670c56377ef17c38389ce4685b0f4e5ae7ed2b0db`
- Active lanes root: `88a446112691b3b583488e8000da8f050f4bbe6f9556ef6a443b814d64a4359f`
- Miner payload root: `954091b917c4c18ee5161c193c75598f92bcc1113afb4ab1367727e5394ec8bf`
- Original reward outputs: 44,000,000,001; 44,000,000,002; 44,000,000,002;
  44,000,000,001; 44,000,000,001 sompi, with original scripts.
- Source accepted fee subtotals: 1,2,2,1,1 sompi.

Source SHA-256: `691da67cbd5770c558b75bba40c608f6573d759e23b91c97bbb1d4a631ed3170` (`replay.blood`).
Fixture manifest SHA-256:
`8a6b351961794057befa52cd76f45c3176c8df7509b4bad41ad8b5f8dbcae787`.
Fixture source SHA-256:
`457e2c8f73c1508a89e959337c4d1ed40b84682351e775e80fa6267d8aa39bd5`.

## Measured tests

- Independent Python generator `--check`: nine exact original sequence and
  reward roots, plus four independent synthetic lane expiry diagnostics.
- Blood check: PASS.
- Blood VM: 14/14, including the nine original independent sequence
  transitions and four synthetic expiry/retention/reactivation timings;
  wrong network and incomplete prefix refused. Full 221-row native
  integration is intentionally not claimed as a VM test.
- Blood native dev: 16/16.
- Blood native release: 16/16.
- Blood lint: 0 findings.

Both native profiles reexecute the same complete original 221-row production
path, not the sequence-only oracle tests. Both also reject the malformed
first public body rather than expose partial result. Native integration checks
all nine expected sequences/rewards/state counts and reconstitutes the final
complete typed UTXO list independently against the actual row-221 root.

No permissions, live peers, signing, keys, funds, nonce searches, or public
publication were used. Verification of original fixed skipped-PoW archive
proofs is not target-valid live consensus qualification.
