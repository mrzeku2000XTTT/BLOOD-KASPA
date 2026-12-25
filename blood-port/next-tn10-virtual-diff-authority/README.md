# Virtual DAA-aware diff algebra, rooted sibling-relative reorg review

Pinned official Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`.
This lane is bounded and read-only. It does not operate a running node,
execute a virtual-state commit, mutate an active UTXO index, claim
current consensus status, or dial network peers. No mining, signer,
private keys, funds or state writes.

## Missing reference step: DAA-aware diff algebra

The existing repo `utxo-state` applies/reverts validated materialized
state but explicitly does not implement upstream's DAA-aware diff
composition. `diff.blood::compose` implements the exact
`UtxoDiff::with_diff_in_place` duplicate remove/add precedence and
DAA-aware cancellation/insertion; `reversed` swaps the add/remove sides.
Immutable inputs, bounded record/side counts, per-side exact unique
outpoint keys and byte bounds are checked. A conservative additional
guard rejects inconsistent full records having the same key and DAA
when they would cancel. Rust's algebra itself only compares key+DAA;
there is no claim that this extra local error is an upstream rule.
Canonical diagnostic diff SHA commits all record data including full
outpoint, script, amount, DAA, coinbase and covenant binding; this is
not a Kaspa consensus hash or UTXO commitment.

The compiled reference oracle extracts actual pinned
`with_diff_in_place`, `as_reversed`, relevant reversed diff
struct/implementation, official collection trait/implementation,
and DAA-aware intersection/remainder operation.
It independently checks 305 canonical one-/multi-key shape
combinations using real public archive outpoint keys (diagnostic
10/20 amounts and DAA0/1 as in upstream tests), full output row
contents, and duplicate error precedence. It also runs the exact
official `calculate_utxo_state_relatively` method in a bounded
in-memory adapter using the actual archived sibling delta, taking
the old branch backward and the new branch forward via cached diffs.
It observes exact reads old692 then new691, resulting diff point
new691 and empty net. No UTXO verification in that oracle is
simulated as a real validated result: cached diff path only, actual
root proof separate below. Three Blood VM and three native tests
pass, check/lint zero. Additional conservative same-key/DAA amount
tamper and duplicate side tests refuse. `diff_from` and incomplete
diff operations not covered.

## Genuine rooted archival sibling review

The previous proven Custom450 normalized Devnet historical archive
accepted-past receipt is row688→691, exact acceptance receipt
`1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e`.
This public fixture is skip-PoW, 1 BPS, K20, maturity 200,
storage parameter 10000; it is not the TN10 network.

The verifier independently traverses the original archive graph
through row692, derives actual selected parent and exact strict-past
mergeset ordering of both competing siblings 691 and 692
([688,690,687,689]), verifies original canonical row692 header and
body roots, exact same work/UTXO/sequence roots, and original
rank 691 > 692 by hash tie. It extends only the **temporary copied**
historical fixture allowlist for row692 and that exact parent/mergeset
roster. Exact previous allowlist SHA
`cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4`,
isolated extended SHA
`a9d8abc82e0f8bb2eedfb2863bb96ac2b812981300f834f5bccdf0a4873e29fd`.
No repo historical source is edited. The native archive review binds
the previous opaque actual accepted roster receipt and re-executes
the existing rooted native historical ChildProof for both exact
original siblings, including selected source own verification,
original ordinary source witness validation and each original child's
own witness validation. The previously unlisted sibling must
independently produce its exact original root; no acceptance flags
or copied root declarations are used instead. This is a new genuine
bounded archived sibling-state proof, not full consensus/finality
validation or a live virtual sink election.

Actual accepted source deltas (selected parent's coinbase then
accepted ordinary per-source diffs) are checked against the previous
opaque canonical acceptance plan, including every accepted original
ordinal/ID/full hash/fee and DAA contextual additions. Both deltas
compose to remove 4 and add 10. Entire canonical before/after index
rows compare against the existing rooted proofs: 1,158 common rows
and 1,164 on each original sibling. Reverse old692 to common688,
then apply new691: both intermediate and final indexed full row sets
and incremental MuHash match their independently rooted original
records. Net diff removes/adds zero, yet selected-chain path must
remove old692 and add new691. Pair rank is tied work with higher
hash new691; this is a bounded pair comparison, not a complete
finality/filtering/sink algorithm.

Original common root:
`499d9e1403bf7c5bd2c0a845283772543a64e501276735dbe374b4960ee7032c`.
Both sibling roots:
`e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022`.
Both accepted diff diagnostic pins:
`b424b776d191c3aa9cd88168e8cc45bdafcf040c7122d856a8093310bf35b1f3`.
Empty net diff pin:
`0f2152603cb398aeeab6f1689819b6d0da946fd16815cb2b83c217d4129671f3`.
Archive receipt:
`d49888f4ddeb7496afee79e514254cb676cb3c89400bbb8dd58977852c4e8b4b`.
Native archive 1/1, check/lint zero; empty predecessor rows refused.
The actual upstream `commit_virtual_state` orders UTXO diff write,
virtual state update, selected-chain changes and one batch flush.
Those source calls are pinned and order-checked by the reference
script; we do not execute them or claim atomic RocksDB persistence.
The immutable certificate records that an empty net diff does not
eliminate the required nonempty selected-chain update. It cannot
issue current authority.

## Current TN10 acceptance still blocked

`current.blood::review` consumes the exact previous opaque current
virtual acceptance refusal receipt
`6bc7fdbc5e122810513c1c0a7e84962ebdf98d4f6272011c9fc4005dd81cee9f`,
bound to the previous source/generation and original body/status
receipts. Four exact candidates' declared UTXO/sequence roots, original
own IDs (23 transactions), conditional selected parent and missing
parent statuses survive. The evidence contains no authenticated
accepted-past roster, no before/after authenticated root, no current
proof/processing pruning/complete windows, and no authority to derive
a diff, reorg or commit virtual state. The current review refuses
a wrong binding; its authority accessor always fails. It has no state
writer, and it is not fabricated from hypothetical diff diagnostics
or the separate archive profile.

Current immutable refusal receipt:
`8598e410ca26f84244cd61651c9a604acd194b8416c884a43b50f7d745586e09`.
Native current 1/1, check/lint zero. Native only for full archive and
current stages; pure diff projection tested in both engines. Earlier
durable-state temporary files lost on the workspace reset were not
re-observed: the exact previous recovered receipts and unchanged
public canonical archive are used to regenerate the provenance
objects, with no new live-store claim.

## Reproduce

Use Blood 0.0.22, Rust 1.95.0, Clang/LLD and protobuf compiler,
the exact previously verified modules adjacent in blood-port and
temporary hydrated original public records.

```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-virtual-diff-authority/verify.py \
 --repo /path/to/BLOOD-KASPA/blood-port \
 --reference /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/hydrated/blood-port \
 --rustc /path/to/rustc --part all
```
Separate diff/archive/current stages can be run independently. Existing
prior fixture generator log lines describe regenerated source vectors,
not newly executed ancillary previous tests. All changes belong to
isolated temporary or durable source workspaces only.
