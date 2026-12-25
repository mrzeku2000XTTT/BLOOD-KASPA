# Independent postbody regression, recovered and rerun

Distinct independently authored QA-worker regression recovered from its
prior source context after the executor reset. Actual regenerated
fixture oracle verified six genuine archived historical header/body
Merkle roots, full hashes and transaction IDs including same-root
distinct header identities, 56 vectors and previous exact official
configured-genesis SMT refusal/empty UTXO. The previous exact production
flow source is recovered byte-for-byte SHA d88493190237034155bc2ec6525ceb42c0a2ef3ad4e506e52c9f51f27548f385.
Fresh check/lint: clean. Actual fresh execution: 15/15 Blood VM and
15/15 Blood native release. Separately attempted external namespace
forgery of SnapshotObservation and Review, expected private-field
compiler refusal. Original pre-reset QA receipt was lost; these are
fresh measurements. No network, state import or proof of sync.

Regenerate with `BLOOD_RESTORED_PORT_ROOT=<BLOOD-KASPA/blood-port> PYTHONDONTWRITEBYTECODE=1 python3 generate.py <pinned-reference> --protoc <protoc> --write`.
Stage the primary sibling package with its recovery_stage.py, remove
only primary staged adapter/tests.blood and adapter/vectors.blood,
add independent regression package (package.blood, fixture.blood,
tests.blood), and append regression workspace member. Check, lint,
test VM and native release against the restored exact production
package. Separately copy forge-denial.blood.txt into the staged
regression directory as forge-denial.blood and expect a nonzero
private-field compiler error, then remove it.
