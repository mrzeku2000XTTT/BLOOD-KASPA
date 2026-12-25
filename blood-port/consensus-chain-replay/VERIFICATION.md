# Local verification

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993); parent workspace staged
Clang 19.1.7 native x86-64 Linux. Offline only. Existing immutable
public reference corpus, original published signatures, synthetic later
contexts/root witnesses.

```
ok: two linked original public Schnorr witnesses; independent three MuHash roots, two driver and three chain receipts
ok: check
ok listed=0 picked=10 executed=10 passed=10 failed=0 skipped=0 refused=0 # default VM filtered vm tests
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0 # native dev full
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0 # native release full
ok: 0 lint findings
```

Earlier unfiltered default VM attempt: eight passed, actual linked two
checkpoint positive refused with `VM byte cap spent (67108864)`.
No cap increased. The full two-signature chain is verified in both native
lanes; each genuine signature and independent checkpoint passes VM
separately. The ten final VM tests also execute actual first source
followed by later contextual wrong storage mass, before-root link,
POV regression and missing coinbase authority; all correctly return no
partial chain receipt.

Independently verified full synthetic chain roots:
- initial 5ed0f9def527670e8f06c83e629cf34a70b3beb1f2c466180221a12c11c11b54
- midpoint 19ca221a8f9b696053c52ca6718da8f69ebd9d28b49387b96dd6ffc94bea6cca
- final 109d7191f87b214adbe8ab850a10126180b542ec8166239afd5db579cee2e4f3

Both native actual signatures produce exact independent local 818-byte
chain receipt digest
2f861069af218cb3e0cbaea82d7043af9bf25abe58523fcbef50415d665265c9.
Fees 2; storage 203; compute 4072; transient 2528. Reversible aggregate
net diff, temporary output spent by second checkpoint and cancels.

Explicitly not fully authenticated real current chain context, historical
block acceptance, full consensus admission or persisted UTXO state.
