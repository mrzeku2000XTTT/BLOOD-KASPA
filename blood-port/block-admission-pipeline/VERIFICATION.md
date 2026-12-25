# Local verification

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), parent workspace native
clang 19.1.7, x86-64 Linux. All fixture data were existing public archives,
no new live queries, no nonce search.

```
ok: 10 independent public same-block identities, body roots, masses and proof checks; 1 fixed negative synthetic proof
ok: check
ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0  # VM
ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0  # native dev
ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0  # native release
ok: 0 lint findings
```

The ten independent complete same-block witness records (29 transactions)
pass candidate identity, isolated PoW and exact body checks; all ten reject
full/subset review completion because actual predecessor context is missing.
The synthetic context-only positive diagnostics are explicitly distinguished
from the combined review's fixed negative PoW. No accepted current real
block or node status. See README and fixture-manifest.json.
