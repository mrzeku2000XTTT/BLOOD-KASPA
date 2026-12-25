# Verification
Blood 0.0.22 with staged native clang19, actual original package sources, pre-existing public fixture source receipts, no network.
- VM 1/1 passed; exact shared path requirement and aliases refused.
- Native release 2/2 passed, check successful and lint zero findings. Native configured local genesis from original isolated reference capture and full existing local authority checked. Reused exact same node sync and intake catalog prefixes, not duplicate stores.
- Actual independent global selection row4996, 6,816 historical UTXOs plus 252 current evidence (global digest 2ad24c8544fc2aff2f4ee4859f378a40cebb57228bcbe931e746959d8d2c0b80) bound to source-replayed native current sync revision0. Clean shutdown and explicit restart to epoch2.
- Advanced existing current isolated-body receipt and archive row4996→5000 via native archival 64-shard WAL and global staging. The underlying newer node recovery could not join the old global selection: native bind/open refused Generation. Old saved startup view also refused new global selection. The coherent selection published exact global revision1 digest aa319ceb428bc9a45de9de5190132236d51b668d28d7bd9175cae71df6b3a31c, archive count6,820, current evidence263. Read-only in-flight and clean post-shutdown reopens passed. Query returns the same RecoveryQuery as unified node.
- Target row8 returned CurrentPartialBlocked with 2 then 4 distinct exact evidence; missing body barrier before, original isolated body removes that barrier after. DurableCurrentTn10Authority remains blocked throughout. Row100 returns ObservedCatalogOnly, an absent ID returns Unknown. Wrong shared paths, archival witness and roster refused.
- Known original archive spend input ff17ce7f5570e34f0afed7243150860a5a4d9c4c3163f7116dce470e475ebe0f:0 (value 44,000,000,001 sompi) present at archived row4996 and absent at archived row5000. Neither archival result proves current TN10 membership. No current state activation, network transmission, public peers, signing, keys or user data.
- Underlying previous modules' VM/native/actual SIGKILL recovery suites rerun after immutable generation accessors and passed independently. New adapter has no new disk mutations or additional WAL and no existing CLI edits. It binds native node and coherent catalog on their genuine persisted source data; external native entry may use the adapter dependency.

Production and test source SHA256:
79e009858a6fafdf4fd589f0bc38abc77499efdd0a499e397d442299a4201706  query.blood
22741faa561ac9a32fe243e3ee8427d7c864d62d5d59029121ad78c34f3635d9  package.blood
2f6cb38ff98b86e3568fa9d966d1150c35671ccc4654bd495826740e93124478  tests.blood
ab4e471e0144b9a0634572f243625217163cb027d16993fcefa10dec108c4e79  test.sh
8f9e6673b39d587a7124a4438610a22ad3b2ab9d204eff754511d01cc70e6dc4  privacy-probe.blood.external

External privacy check passed: an independent package attempted to construct View from a startup.View, global View and unbound RecoveryQuery. Blood compiler rejected it with privacy_violation: priv struct literal. Full actual source check/lint0 again before the expected refusal.
