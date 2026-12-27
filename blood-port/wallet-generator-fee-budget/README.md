# Blood watch-only wallet: exact output mass and bounded generator fee budget

This extends the existing Blood-native archived unsigned payment planner, not a live wallet. The new `archive-plan-budget` command lets the caller enforce a fixed sender-funded fee budget against the concrete transaction's mass with recipient/change outputs. All caller-provided funds are references to public historical fixtures. No keys, signing, broadcast, current fee recommendation, wallet custody, or live admission.

## What is new and what is reused

1. The older planner separately implemented the SDK's V0 size, compute, transient, relay and storage arithmetic. This change replaces that duplicate calculation with the existing `wallet-versioned-mass-estimate` package from the pinned checkout. The previous archive-specific contextual mass (parameter 10,000) remains separate, preserving the historical transaction bytes.
2. The already-tested Blood mature-roster iterator and four-source intake is reused byte-for-byte. It still polls deterministic source order and explicit priorities, and skips covenants. Its snapshot implementation is included for reproducible staging until the architect publishes the earlier iterator package.
3. SDK `Generator::calc_transaction_fees_for_outputs` uses the greater of the relay floor (based on non-contextual mass) and caller fee rate multiplied by transaction mass; sender-funded `Fees::SenderPays(priority_fee)` then adds the priority surcharge. The new quote composes those existing mass/relay calculations with this sender obligation. It prices the **exact normalized mass** of concrete inputs/outputs, unlike the original generator's earlier approximate `transaction_mass` variable (upstream TODO). It does not claim parity with the SDK's approximate change-selection algorithm.
4. The fee remains the caller's explicitly selected fee subject to the explicitly selected ceiling. The quote is a lower bound checked for each deterministic candidate. It never raises the fee, removes change to pay more, changes the canonical draft bytes, creates compound transactions, or assumes payment authority. The no-budget command still uses a zero optional rate and surcharge. The additional `feeBudget` JSON field is additive; every result explicitly bears `liveFeeQuote:false`.
5. The rate policy covers integer sompi per mass unit from 0 through 1,000,000; at the accepted standard mass limit (500,000) the product is exactly representable in Rust's f64 and u64. Fractional rates and overflow/oversized priorities are refused. A transaction exactly at the 500,000 standard mass limit is permitted; the adjacent gram over is refused by the quote. The original 128-input archive bound and all earlier root/availability and independent review checks remain.

## CLI

The new command shares all prior arguments, then adds integer rate and fixed sender priority surcharge, before optional priority outpoints:

```
archive-plan-budget <archive prefix> <4996|5000> <watch token> <recipient> <watched change> <amount sompi> <fixed fee sompi> <fee ceiling sompi> <smallest|largest> <max inputs> <rate sompi per mass> <priority sompi> [txid:index ...]
```

For an original archived transaction whose measured mass is 3,154 and relay floor is 315,400 sompi, an integer rate of 300 gives a rate floor of 946,200. Adding 53,800 yields an exact minimum total of 1,000,000 sompi. The same fixed fee and canonical transaction that were valid before still pass; increasing the surcharge by a single sompi makes this budgeted two-input prefix fail. With additional candidates permitted, the planner may search another deterministic valid prefix, but never exceed the requested fee.

## Tests and reproduction

No network is required. Set `NODE_CHECKOUT` and `RUST_CHECKOUT` to already available local Git checkouts containing `22b2906cf8908b280af64f38af77d9c31dcde30d` and `2607c4629fe3eddad4e957247c6955358fc96e04`, respectively, and `BLOOD` to the absolute Blood 0.0.22 executable with its native compiler, linker, and runtime available.

```
python3 check-reference.py "$NODE_CHECKOUT" "$RUST_CHECKOUT"
./integrated-test.sh
```

The scripts never change the checkouts or take wallet information. All staging, compilation, archived public fixture provisioning, and native CLI smoke checks occur in a new temp directory with a separate compiler database. The integration invokes the real frozen wallet CLI tests (not a facsimile), runs the four new budget tests in VM and native release, then invokes the added native CLI command. It checks exact output transaction identity, sender-paid rate/priority boundary, one-sompi refusal, invalid-rate/oversized-priority refusal, and byte-identical saved archive files.

Pinned source: [Rust generator fee composition](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/tx/generator/generator.rs#L660-L693), [fee rate](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/tx/generator/generator.rs#L874-L876), [sender priority addition](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/tx/generator/generator.rs#L935-L945), [final actual mass check](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/wallet/core/src/tx/generator/generator.rs#L1225-L1236). `check-reference.py` verifies the exact original file hashes. The Rust SDK itself was not run; new expected fee comparisons derive independently from its pinned formulas and original archive oracle.

This is not multi-stage generation, a current transaction-builder, live node synchronization, fee-market estimation, or fully implemented Rust wallet transaction generation.

The final compiler/test/build and original CLI run completed on the pinned source. The first added CLI run passed its assertions but could not serialize its provisioning-path entry to JSON. The harness was corrected to produce plain-string metadata; the exact same compiled native binary was then exercised against a separately provisioned fresh archive and produced the complete receipt. Both the initial receipt-generation failure and the successful corrected run are retained in the evidence. The architect can rerun the single corrected end-to-end script from a fresh checkout.
