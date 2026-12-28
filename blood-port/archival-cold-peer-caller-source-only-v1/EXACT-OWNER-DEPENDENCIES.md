# Frozen cold-owner source dependency and caller overlay contract

- Original Rust v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04 is reference only.
- Prior accepted source-only PR183 head d2ab7947b8900db49491392f10725a74bf63dd29, prospective399 SHA e7172e1f73c29bca9d5c69cbd5c62f9bde5c5535e46177bb66d9b4a879ecf3b9. Prior caller Git da918d602e0a4f7ea89d6a35cd4f891eae966727, SHA 21df73f3a20beb9d06ccef50d6c5f47e40d0278c571b2c3c9c452106c06021e6, 2355B. Prior setup Git77116577c003169ba88bbd0a203c9f36d50c0034, SHA b599f7e8b90f8cb86933a3e31ac86557573ce4c3ff22dcacb863e6b9e16e72bb.
- Bob's exact separate [PR187](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/187) source-only head 0cf2881bb6542948792d7f904f7ca79080b319e3; independent Storage static review pin20849f4c57e708a7c44345529e2a81fa7619d2b10a14b25c71048374c2381bca. All20 public text files rehashed and Git matched by two independent workers; manifest 19 entries verified, self SHA50ea9b427d7da5f3d76138748b66da1a3e90b8da68609b25d5704a2054b30cef. API JSON Gitf35194714144e41a5418996fdec1ba2d9f84f8bf 5086B SHA172925a4219e7d15e573d0572e572bb41dfc7d8c51c3a0b3413f3a5e713129d1. Source-only, not actual callable runtime.

Existing #187 exact dependency overlay, referenced not republished or altered:

| Stage path | SHA-256 |
|---|---|
| complete/cold_peer_owner.blood | a725ee46ec1424d89c5a067f63d08d3c11bc7bf90f2ea1a4692cb85180044839 |
| complete/peer_view.blood | ba5aa4c6e379dd6fcef618b825b4798b24fa2d0824b85193f0c44dcd6b1876b1 |
| complete/smt_state_handoff.blood | b1d620b7e2a8db8d911b0ac2bb0114a55c784bf0bd54daea3525331fac8e92e3 |
| complete/state_handoff.blood | 6e84422674922584199cad0a0757e07d612e9e69e956bd61f7f0df35d0fc25e6 |

Bob's proposed #187 400-path source ledger aabae8efed1c0878cf2c4966880395496ba2840f847208b56f024ddd1a73a5cb (36515B) independently reconstructed exactly: 396 of original399 unchanged, three replacements, one owner addition. Final BK020 prospective400 ledger SHA6edfbc2688f5e4bee7201e2934fd00c63edfaad4b697e84f99175ef4e50534b5 (36515B): relative #187, 399 untouched and one caller replacement; relative #183, 395 untouched, four replacements and one cold-owner addition. No deletions, no manifest/deps/cap changes. Proposed caller 5153B SHA21dbe32b7d17208274685c1f7b9d981980dda7ae41331b079a1005d26457c97d Git4c8fc05f503814ce370e9d2a64929f875f4d875e preserves exact original 2355B prefix.

Private same namespace kaspa.archive_complete: exact source API returns Result<ArchivePeerService,Error> from reopen_exact_historical_peer(six original byte buffers, LivePaths) with Fs. Earlier harness returns Result<(),BK018FixtureHarnessError>. New conditional source maps exact ColdOwner(Error) then Harness(existing). No type/borrow/effect/compiler validation has run; source compatibility only. Independent source/API lane checked 15 old public Blood dependencies and seven derivation-script pins. Missing actual packed data, exact toolchain/isolation and externally generated vector remain blockers. No actual source stage materialization.
