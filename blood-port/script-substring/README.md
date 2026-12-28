# Script substring

Pinned substring helper from Rusty Kaspa v2.3.0 `substring` in
`crypto/txscript/src/opcodes/mod.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`MAX_SCRIPT_ELEMENT_SIZE` is 1000000.

`script_substring_status` follows that Rust order. If `start > end` it
returns 1. Otherwise `diff = end - start`. If `diff > 1000000` it returns
2. If `start > data_len` or `end > data_len` it returns 3. Otherwise it
returns 0. A diff of 1000000 is allowed. `start == end == data_len` is
status 0, the empty slice at the end. `start == end == data_len + 1` is
status 3. An inverted range is status 1 even when both ends are inside
the data. A diff above 1000000 is status 2 even when the data is shorter.

`script_substring` returns `data[start..end]` when the status is 0, and
an empty vec otherwise. This package does not execute a script.

| Check | Call | Result |
| --- | --- | --- |
| inside | status(4, 1, 3) | 0 and bytes [2, 3] |
| empty start | status(4, 0, 0) | 0 and empty |
| whole | status(4, 0, 4) | 0 and the whole input |
| empty end | status(4, 4, 4) | 0 and empty |
| past end | status(4, 5, 5) | 3 and empty |
| inverted | status(4, 3, 1) | 1 and empty |
| overlong | status(0, 0, 1000001) | 2 and empty |
| exact cap, short data | status(0, 0, 1000000) | 3 |
| exact cap | status(1000000, 0, 1000000) | 0 |
| empty interior | status(4, 2, 2) | 0 and empty |

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
