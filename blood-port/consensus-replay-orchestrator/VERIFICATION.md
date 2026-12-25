# Local verification

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), parent workspace native
Clang 19.1.7, x86-64 Linux. Source-only integrated workspace. No private keys,
new signing, network, mining, wallet or funds.

```
ok: original upstream signed transaction with independently derived mass/IDs/state outputs, two canonical public same-block wire fixtures
ok: check
ok listed=0 picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0  # VM
ok listed=0 picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0  # native dev
ok listed=0 picked=7 executed=7 passed=7 failed=0 skipped=0 refused=0  # native release
ok: 0 lint findings
```

Actual original published Schnorr witness passes actual standard context
and accepted-state replay under explicitly synthetic trusted state/context,
with exact fee 10,000, storage commitment 144, compute 2,036, transient
1,264 and two independently predicted output entries. Duplicate or invalid
next row never alters returned base. Actual public queue proof/body
isolations succeed but missing real authenticated predecessor context
blocks UTXO staging, as required. No current public block has passed full
admission or the authenticated complete queue-to-UTXO branch.
