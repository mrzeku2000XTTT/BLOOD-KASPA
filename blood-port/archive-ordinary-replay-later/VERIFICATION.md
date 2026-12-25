# Verification receipt

Original pinned archive SHA-256:
b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.

The entire actual original prefix through row320 is replayed from Devnet
genesis and verified on actual selected-parent branches. The prior sealed
proof enforces exact original 221-row accepted-state validation; the general
sequence engine recomputes and checks all 221 earlier sequence commitments,
and all 99 later rows222..320. Native historical later adapter checks
278 source ordinary acceptance occurrences and 99 child own signed proofs
in their actual UTXO contexts, zero actual declines. Counts are per accepting
POV, not unique transaction count. Child own spends remain unapplied in
their own accepted-past root. Native test verifies exact all 99 later
state/reward/sequence receipt rows and performs an independent full
MuHash rebuild from the last complete 422 typed UTXO records.

Row320:
- Selected parent row316, ordered merged sources [316,318,317].
- Actual accepted fee subtotals [2,2,1] sompi.
- Actual payouts [44,000,000,002;44,000,000,002;44,000,000,001] sompi,
  exactly original script version and miner scripts.
- UTXO root 7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1.
- Sequence commitment 3e49d1335e17301a0e36d3400a1818b18920f9664f0fe11950a0d7381094067d.
- Lanes root 64a900cb14b214846112804cfbd9b79b27e34cbe5cb3c9c2e6d2598c94a8f5d4.
- Payload root a1de9ac63d1923a9a70f0e0e68a57ecb3a0b8d5694b0418855d13f63ae1450b5.
- State root 05c2d87343a71a5971b70fd6c078b99b169ef9aaa63b9c2a61d379c4a54aef12.
- Activity root b88bb91d98eb488edeade5f99d7c4ead24fb68978ce56bed5771b79d0a4ea3a6.
- Inactivity shortcut blue score 118, header id
  8697ae71a3516ae9453b58782925321e9050832b146f64fac75abb89d121e6d3,
  sequence 12335b20c53fa71108fdc0f77c6d4fc26d685d086d07a4a788140e6f766ba4ce.

Source SHA256 4098ab6095d4321bf5af618422f4157a8eb2a063348a203703da5c8959906ba8.
Fixture manifest SHA256 467e0ffe568230e2ac7e070d3253be83a1c35f473a6b4410658e668ccaa3333b.
Fixture source SHA256 2ccda1c1b5bb0aa77022fa390e794a462a8bad59a46ae977d2176588e3c2646d.

## Measured tests

- Independent generator --check: 99 actual original state/reward/sequence
  receipt rows; 278 actual acceptance occurrences and 99 child own witnesses.
- Blood checker PASS.
- Blood VM 1/1 scope/incomplete prefix rejection; no claim full 320-row
  actual replay fits the default VM allocation cap.
- Blood native dev 3/3.
- Blood native release 3/3.
- Blood lint: 0 findings.

Both native profiles run the entire 320-row production replay, compare all
99 later checkpoint rows, reconstruct final UTXO root, and reject mutated
original header before processing. The independent generic sequence package
also ran its actual 320-receipt scan on both native profiles.
Original custom skipped-PoW archive only, not live full consensus admission.
