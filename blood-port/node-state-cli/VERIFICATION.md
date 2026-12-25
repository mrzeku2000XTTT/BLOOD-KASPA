# Actual native CLI verification

Toolchain: pinned official Blood 0.0.22 (#22a8a91f), privately staged
verified Clang 19.1.7, offline source-only common dependency workspace,
disk-backed TMPDIR, no verdict cache. Actual prior package source files
staged unchanged; duplicate helpers checked for byte equality, only
temporary manifest paths/names adapted.

Final:
- `python generate.py --check` passed, including all previous independent
  chain, persistence and service fixture generators.
- `blood check` passed.
- `blood test --engine vm -k "vm "`: **3/3 passed**.
- `blood test --engine native --dev --timeout 120`: **3/3 passed**.
- `blood test --engine native --release --timeout 120`: **3/3 passed**.
- `blood lint`: **0 findings**.
- `blood build kaspa.node_state_cli.main -o .../blood-state-lab`: passed.
- `python smoke_cli.py <actual native binary>`: **34 separate native
  subprocess checks passed**, no mocked command/expected-output-only proof.

Binary built in this run: Linux x86-64 ELF 64-bit PIE, stripped,
dynamically linked, GNU/Linux ABI, 538,864 bytes.
SHA-256:
`4916346e816eb6bedd6eba564a33fa376954fb4e2f2adfd4f18025055adaa130`.
Not a Windows or macOS executable; those native platforms unverified.
Rebuild source in compatible verified offline environment rather than
assuming an identical binary hash on differently assembled toolchains.

The VM/native unit tests cover strictly recognized command grammar, exact
digest pin, explicit inverse switch, refusing arbitrary paths and live
network startup commands, independent exact full canonical service
status outputs for three physical state images and correct explicit
OfflineClaimOnly evidence scope. Actual storage mutation, actual two
signature chain replay, and fresh process status/retry/inverse checks
run native; the preceding replay/persistence modules transparently
document the unchanged VM 64 MiB allocation cap for full positive replay.

## Subprocess evidence

Actual smoke starts fresh native process for each call in disposable
private temporary cwd, with no knowledge retained in a previous process.
It checks exact entire canonical JSON and independent `statusHex` for
revision 0, replayed revision 1, and reversed revision 2. Published Go
corpus source digest
`f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055`.
Two genuine unchanged public historical Schnorr witnesses at fictional
later checkpoint contexts; no genuine accepted current network block
claim.

- Help/version/pin and refusal when no arguments, mainnet/testnet
  live-style launch, missing offline token, arbitrary path, wrong digest,
  missing inverse flag, absent state.
- Real durable init of exact 429-byte initial physical image, 24-byte
  initial WAL header and independently generated 1,775-byte retained
  intent. Expected intent digest independently recomputed by Python
  `hashlib.blake2b(key=b'BloodReplayIntentV1', digest_size=32)`.
- Clean fresh-process initial status; duplicate init, wrong expected
  phase, incorrect pin, missing or even explicit premature inverse
  refuse without changing any of the three local files.
- Changed retained intent byte refuses before mutation, all files
  unchanged; test restores exact fixture in its own disposable scratch.
- Actual replay of two linked original signed transactions with exact
  independently expected final MuHash root
  `109d7191f87b214adbe8ab850a10126180b542ec8166239afd5db579cee2e4f3`,
  revision 1, four UTXO records. The original checkpoint remains
  unchanged; actual WAL grows. Canonical independent status hex is
  exactly 1,098 bytes decoded and matches all expected bytes, including
  the exact private local BRCCHAIN01 receipt digest
  `2f861069af218cb3e0cbaea82d7043af9bf25abe58523fcbef50415d665265c9`.
- Clean reopen and exact replay retry same state bytes with no further
  filesystem change; wrong status phase or absent inverse flag refuses.
- Explicit inverse produces fresh revision 2, restores two original
  records and original independent root
  `5ed0f9def527670e8f06c83e629cf34a70b3beb1f2c466180221a12c11c11b54`.
  Actual WAL grows once. Independent clean reopen and exact inverse retry
  match every expected 280 status bytes, no second inverse write. Stale
  forward replay fails and leaves files unchanged.
- Incomplete physical WAL injected after inverse in disposable test
  refuses clean status and replay with no automatic repair/file changes.
- Separate scratch cases protect pre-existing reserved regular and
  symlink paths on init; even a symlink to exact pinned good intent
  bytes is refused by subsequent no-follow regular input check.

See `smoke-vectors.json` for independent complete expected canonical
snapshots, status bytes and original intent; generator first reruns
previous fixture verification. No user files, live peer, funds, keys,
signing, real network admission or public-network activity.
