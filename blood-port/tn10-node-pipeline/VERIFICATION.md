# Verification receipt

Actual publicly captured current TN10 complete original header bundle and
same-block bodies from original batch SHA256
e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e.

Bundle commitment f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1.
Independent generator verifies all 251 canonical header identities against
original fixed capture, reuses independently recomputed actual first ten
same-block body canonical preimages and hashes, compares original body roots,
canonical local intake SHA256 and every original input outpoint/ref/ordinal.

Actual first 10 bodies:
- Rows0/1: 7 and 14 transactions, 48 and 55 input refs respectively.
- Rows2..9: one coinbase each, no input refs.
- 29 total transactions, 103 input reference occurrences, 55 unique outpoints.
- Both initial rows include genuine signed input bytes; this module does
  not authenticate their scripts/amounts/UTXO availability in current state.

Actual full native test:
- Reveals rows5/0 within verified 251-row pool. Row1 body refused while
  hidden, actual row5 body isolated, row5 waits for missing direct.
- Actual partial current row5 window attached; hidden parent row1 checkpoint
  refused. Full monotone reveal refresh clears relative missing direct
  but leaves unknown ancestry and authenticated predecessor status blocked.
  Exact current row1 declared parent UTXO and sequence roots exposed with
  predecessor_authenticated=false. Row5 window and parent window evidence
  attached without upgrading authority.
- Original wrong body attacked against row0 rejected at real body Merkle
  gate, then original independently protobuf-encoded body accepted in
  actual existing queue; no fake root or modified body. Exact canonical
  witness retrievable, accepted-past authentication false.
- All ten actual same-block bodies pass body isolation, repeated identical
  body idempotent, different body cannot overwrite immutable accepted
  evidence. Real queue remains WaitingHeaders even when parent headers
  are relatively visible, because no predecessor status authenticated.
- Genuine configured TN10 genesis MLS comparison receipt attached to
  actual current partial checkpoint. It reports current selected-parent,
  DAA, PMT and processing-pruning imports unavailable.
- All 251 row-specific prepare_write evaluations return concrete
  WriteBlocked reports; 42 unresolved external refs, zero actual writable
  candidates, zero current live admissions. No writer is called or
  storage authority manufactured. Visibility rollback refused.

Source SHA256 596ecc7137b36e131f548eb038465f100f2937ef0d53d78a31cc4a707c679d77.
Fixture manifest SHA256 72942599b34155792623f146fe7ba58cf3e979e34f9e7054a021e0f433d14db4.
Fixture source SHA256 9299746cadab5ce38a1b13b8b9b5e4e3fc66a87c5cd31c543e937a9bd882d800.

## Measured tests

- Independent generator --check: all 251 source identities and ten exact
  same-block body refs/digests, 29 transactions, 103 refs/55 distinct.
- Blood checker: PASS.
- Blood VM: 1/1 actual single current header/body, wrong-root retry,
  idempotence and denied write.
- Blood native dev: 2/2 (single proof and full actual251/10).
- Blood native release: 2/2.
- Blood lint: 0 findings.

Offline current evidence only. Missing authenticated predecessor/accepted
state, windows, full context, pruning/sequence and writer remain hard
blockers. No network, credentials, signing or persisted admission.
