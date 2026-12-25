# Actual verification of native watch-only command line

Production native wallet and real prior native node binaries compiled from
isolated pinned Blood 0.0.22 source. Production check OK, lint zero; two VM
and two native tests passed. The *test-only* archive-provisioning entry
needed a build-entry selection correction (no production code change);
after correction, a separate native binary built and ran in the same
isolated verified stage. The production wallet binary had already built
before that test-only writer was introduced. Its read-only process tests
were then completed against the two independently built executables.

25 actual native subprocess calls verified, of which 21 used the
watch-only wallet executable. The real native node lifecycle was
initialized and subsequently consumed its recorded original evidence
generation. On each stage, local RPC/node status remained unsynced; wallet
current balance was explicitly unavailable/null (exit 3). Both actual
64-shard stored historical archive generations were independently
initialized/advanced by the separate lab-only writer and read by the
wallet. Exact original row 4996 (6,816 rooted rows) and row 5000
(6,820 rooted rows) balances matched independent SDK maturity oracle.
Malformed, missing, wrong row, cross-network/duplicate, corruption of
local genesis, archive marker and a genuine referenced archive shard
refused (nonzero), with no read-only writes. All before/after file-tree
SHA-256 comparisons proved no read-only modification. Unsupported sign
and broadcast commands returned refusal.

Three actual external compiler-negative privacy probes rejected sealed
Current construction, sealed Archive access and a private original-fixture
helper. No bypass probe was executed. Logs are path-sanitized; source
and fixture pins are unchanged. A fresh corrected one-command runner completed independently with exit 0, repeating both VM/native tests, all 25 subprocess checks, both real archive roots and three privacy refusals. See final-verification.log; the production build and test-only writer were again isolated.
