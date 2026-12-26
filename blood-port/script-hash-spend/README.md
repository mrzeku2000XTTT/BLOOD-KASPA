# Script hash spend concatenation

Pinned Rusty Kaspa v2.3.0 `pay_to_script_hash_signature_script` in
`crypto/txscript/src/standard.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_hash_spend_script` prepends the caller prefix unchanged, then
appends the canonical data push of the redeem bytes. It does not hash
the redeem script. It does not create the prefix. Empty redeem bytes are
the single byte `0x00`. A one-byte redeem of 1 through 16 is the single
byte `0x50` plus that value, so `0x01` becomes `0x51` and `0x10` becomes
`0x60`. A one-byte redeem of `0x81` is the single byte `0x4f`. Any other
one-byte redeem is `0x01` followed by that byte, so `0x00` is `01 00` and
`0x11` is `01 11`. Length 2 through 75 is the length byte then the
payload. Length 76 through 255 is `0x4c`, the length byte, then the
payload. Length 256 through 65535 is `0x4d` and a little-endian u16.
Longer data is `0x4e` and a little-endian u32.

A canonical encoding that does not fit is none. The script budget is
1000000 and it applies only to the canonical redeem encoding, not to the
prefix length. An element length above 1000000 is also none, checked
after the script-budget check. A redeem payload of 999995 bytes fits.
999996 bytes is none. Blood tests do not allocate those two payloads.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Prefix | Redeem | Result |
| --- | --- | --- |
| empty | empty | `00` |
| `01 02` | empty | `01 02 00` |
| empty | `01` | `51` |
| empty | `81` | `4f` |
| empty | `00` | `01 00` |
| empty | `02 03` | `02 02 03` |
| `aa` | `02 03` | `aa 02 02 03` |
| empty | 76 bytes of `0x22` | starts with `4c 4c` |
| empty | 256 bytes of `0x44` | starts with `4d 00 01` |
| empty | 999995 bytes | some, encoded length 1000000 |
| empty | 999996 bytes | none |

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
