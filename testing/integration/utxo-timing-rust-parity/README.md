# Differential check of the existing Blood UTXO timing rules

Run from a BLOOD-KASPA source checkout with offline copies of Python 3, Blood 0.0.22, Rust 1.95.0 and the official Rusty Kaspa v2.3.0 checkout (reference commit 2607c4629fe3eddad4e957247c6955358fc96e04):

```sh
python3 check.py --upstream /path/to/rusty-kaspa --blood-repo /path/to/BLOOD-KASPA
```

The command location can vary; both arguments are explicit checkout roots. Override `RUSTC` to select rustc. Pass `--native` to additionally test the Blood native backend when configured. No network or wallet is required. Temporary output goes to the OS temporary directory.

The runner SHA-256 checks the reference source, extracts the **unchanged** Rust `check_transaction_coinbase_maturity` and `check_sequence_lock` bodies and mask constants, and compiles them with checked integer overflow against a minimal one-populated-input adapter. It stages BLOOD-KASPA’s **complete unmodified** `transaction-context-validation/contextual.blood` with its existing local dependencies, then compares its public `coinbase_mature` and `relative_finalized` outputs with the Rust results. There is no new runtime implementation, no change to existing consensus behavior, and no network data is manufactured.

The shared-domain corpus includes DAA values 0 and i64::MAX, the 999/1000/1001 maturity edge, disabled and masked relative locks, upper-bit noise, ordinary and coinbase flags, and seeded cases. All Rust outputs come directly from execution; Python does not decide expected verdicts. A separate four-assertion fixture checks that Blood rejects values outside its declared signed-arithmetic domain. Those guards are **not** presented as reference consensus rejections.

This is a pass/fail test of two individual predicates on 10-BPS/1,000-score maturity settings. It does not establish authentic input history, multi-input ordering, database state, transaction or block validity, wallet safety, or a running node.

Verified against BLOOD-KASPA dd615a2ad02a18df5f1171c8efcde23c9b98b7b1. Its contextual.blood SHA-256 was bf176ccad53ae6c0f535389470949f7d6c5b2168c1bb9fd8719e45a0de87c27e. The compiled reference and both the Blood VM and native backends matched on all 2,076 shared-domain verdicts (1,038 inputs × 2 checks), and all four separate range assertions passed. Blood reported 53/53 grouped tests **on each backend** (VM and native), zero refused/skipped/failed. Native Blood used Clang 19.1.7.
