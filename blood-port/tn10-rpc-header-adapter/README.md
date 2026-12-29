# RPC full-header adapter

Input-driven adapter for a supplied Kaspa RPC header record. It decodes the record, builds `kaspa.header.Header`, and hashes it with `kaspa.hash.header_hash`. It does not copy the header parser. A temp workspace adds that package as a second member and checks the copied bytes.

The pinned reference is rusty-kaspa `2607c4629fe3eddad4e957247c6955358fc96e04`, used only to fix the field layout. It is not a runtime dependency.

## Records that are accepted

- Protobuf `RpcBlockHeader`. Parents are repeated expanded `RpcBlockLevelParents` (field 12). Hash fields and `blueWork` are hex strings. `hash` (field 15) is the claimed id and is not hashed. `version` above 65535 is refused rather than cut down to 16 bits. An omitted consensus field is refused. Proto3 zeros are not invented. Unknown field numbers are refused, including `cumulativeLevel`.
- Public JSON uses the same names. `parents` is a list of `{parentHashes:[...]}`. `blueWork` may be the official stripped hex (`83d44e04aaba0`) or the captured even text with a leading zero nibble (`08377418cc6308`). Both are the same integer.
- RPC-core JSON uses `parentsByLevel` as an array of arrays of hex strings. That is the expanded vector, not a compressed run.

`current_adoption_allowed` is false. A matching digest does not adopt a tip, a pruning point, or a peer.

## Records that are refused

- The one-level public point `640d362f…` and its parent `1d2aa58b…`. Their supplied levels are kept. The recomputed ids are `c40a62c0…` and `e6e444b9…`. No parent level is added.
- A REST object that still has `verboseData`.
- P2P `BlockHeader` bytes. Those parents are compressed, the hashes are raw `Hash` messages, and `blueWork` is raw bytes. They are not read as RPC levels.
- Dropping the last level of the 61-level control recomputes `64ab13e9…` and does not match `395c91a2…`.

The 61-level control `395c91a2…` and corpus header `8fd74661…` match through protobuf, public JSON, and the control also matches through `parentsByLevel`.

## Checks

```text
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

Native release needs the Visual C++ x64 environment and `BLOOD_CC` pointed at clang. `verify.py` uses `BLOOD_EXE` when set, otherwise `blood` on `PATH`. It stages a temp workspace, asserts the four header-parser sources are unchanged, then runs check, lint, and `blood test`. The same change hardens the public projection preflight: the field roster is capped at 269 starts, and the next parent hash is refused once the declared count or the running 4096 total is reached.

Schema details are in `SCHEMA.json`. The source reads are in `SEARCH.json`.
