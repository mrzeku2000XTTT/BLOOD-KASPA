# Receipt-qualified existing archival index: cold selected-chain queries

The KBAIDX02 original qualified archival index, logical checkpoint/WAL, and explicit stable-prefix recovery owner are reused unchanged on disk. The opaque Verified owner now retains the already-replayed bounded original source in memory for full-body queries. No new database, duplicate persisted full block corpus, current RPC service, public peer, or current admission/UTXO authority.

## One read identity, exact disk witness

open_clean validates the existing immutable verified catalogue, replays the original journal and refuses an incomplete tail. The existing owner checks the exact selected tip/path marker, every physical UTXO and metadata row against the sealed archive proof, and actual original root. The local ReadIdentity binds:

- Original source digest and immutable catalogue digest.
- Exact local revision and archived tip ordinal/hash.
- Original accepted-past UTXO and sequence commitments, selected-chain path digest and UTXO count.
- Exact SHA256 of the recovered original physical checkpoint image.

KBAREAD1 hashes these fields in canonical fixed-width form. ReadSession is opaque: only a successful clean replay/identity match constructs it. This digest is information for archived reads, not an import permit or evidence of current spendability. The initial status operation obtains the latest local identity; GetBlock and GetChainState require that identity. Both prepare an entire response and revalidate the actual active identity and snapshot before releasing it. This is the existing serialized single-writer lab contract, not a lock or guarantee of multiwriter linearizability.

GetBlock finds the requested hash through the existing reverse index, binds the exact retained source ID/header/body bytes and SHA256 against its indexed record, re-hashes and parses the canonical original header, decodes the typed original body and checks the actual body Merkle root. The result includes full original header preimage, body wire, typed transaction projection (canonical preimage, ID, full hash, version, counts, subnetwork, gas, locktime, mass, payload), and explicit membership/height on **the selected chain at the requested view**. A sibling remains queryable as original archival evidence without promotion. Genesis is an index sentinel: no pretended complete genesis body. This local interface is not an implementation of current Rust RPC GetBlock's full optional verbose or network behavior.

GetChainState returns the original selected chain row/hash path, and every typed UTXO value from the already-sealed active archived state. Each record's canonical key/value is compared with both the versioned immutable index lookup and actual recovered physical checkpoint first. No current balance or spendability judgement.

## Independent cold-process test

A separately compiled fixture-only writer sets the three existing generations, 220→222→221. Its write entry is absent in the native query entrypoint. Every query launches a fresh process that rebuilds the sealed archive proof and reopens the same three private files. The Python oracle reads the exact pinned original Rust archival JSON and prior independent original-source/checkpoint receipts: it reconstructs expected header/body content, canonical transaction hash preimages, full selected paths, exact typed records, and the read identity without consuming Blood output.

- All **9** full native block responses (three known original blocks at each of three distinct generations) and **18** typed original transaction projections match.
- All **665** exact UTXO records across three full chain-state reads match (217,224,224).
- Original siblings 222 and 221 have equal UTXO and sequence roots, different selected paths and read identities. The old pinned GetBlock/chain queries refuse; querying the other sibling in the new view produces onSelectedChain:false. The owner-level native test opens an in-memory session, changes equal-root selected tip through the actual journal, then proves read_still_active rejects that old session.
- Both generations' stale request identities, unknown hash, genesis sentinel, malformed identity, current/write commands, and copies with corrupted catalogue or incomplete WAL refuse. Every read/refusal verifies byte-identical private files before/after.
- 34 fresh native subprocesses: 3 separate fixture writes, 31 read-only calls. No current-state or spending claim. Distinct network namespace, no external communications; no signing, keys, funds or live files.

The archival root remains c07c545a01c78102e6c900942990972f47868b17b09d91407871f6b32d16df59; exact original row-221 checkpoint image SHA256 1e6b95a3905e8e489dfd3d9e2887548ab4481e2b68de8c4536a77aea070d983e. See VERIFICATION.json for exact identities, all results and source hashes.

## Reproduce

Blood 0.0.22, staged Clang/LLVM19, official Rust reference pinned at 2607c4629fe3eddad4e957247c6955358fc96e04, private disk workspace. The source-only stage is additive; owner-only excludes CLI test writers and fault hooks. Repro verifies the pinned independent prior original-data oracle, stages owner-only regression tests, separately builds query and fixture-only writer executables, and verifies cold processes under new user/network/PID namespaces.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-receipt.json
```

Optional --accepted, --join, --partition, --prior, --crash locate exact earlier source-only packages before publication. The lab adopts no external current state and has no network listener. 
