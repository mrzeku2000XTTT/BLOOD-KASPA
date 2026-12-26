# Post-26 nonzero archive append gate

North Star: one independent Blood node speaks the Kaspa protocol on the Kaspa network. This package is the next bounded gate after 26/100. It does not raise that score.

Milestone 26 durably selected original Custom450 sibling row 691 over row 692. Those two blocks share the UTXO root `e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022` and 1,164 rows, so the physical store reused all 64 state shards. The original selected child of 691 is row 695. Its accepted past is a different set: 4 removals, 12 additions, 1,172 rows, root `bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812`.

The 26 writer cannot represent that step. It allows one forward replacement, one reverse replacement, an unchanged highest index, and zero changed state shards. Applying the full 692→695 plan on top of the 26 store would also delete 692 and rewrite 691, which are already settled in that generation.

## What this gate admits

One archive-only append, and only from the published 26 child marker `480095a2a705331e1734ded0984acb14e77f8d84fe3cc75503804681bc204e87`:

- Active tip `b221a50c…` (row 691) to `c490e188…` (row 695).
- Selected index 234→235, highest 233→234, three map operations: write the new reverse entry, write the new forward entry, set the highest index.
- The exact 695 forward diff, pin `59b40b09484b7c388a149a2d36634281182949e022dedc14de458baedb1c7e9f`.
- State shards 19, 22, 26, 28, 30, 42, and 44 change. The other 57 stay byte-identical.
- Row 695 sequence `ca6d9bba…` stays a declared header field. Header validation, sequence authentication, notification dispatch, lane-tree writes, and current authority stay false.

The pre-26 marker, whose tip is still 692, is refused. So are an equal-root update, a short diff, a wrong shard set, a claim that every shard was reused, and the seven-operation 692→695 plan.

## What was executed

`verify_append_gate.py` replays the pinned public archive `blocks.json.gz` (`b52e16ae…`) through the existing original-source reconstruction. All 696 original UTXO roots in that prefix match. The script rebuilds the published combined receipt `69bce923940ac404c733e49be5c0e1176a89f4e5d6bfe1c938e7f43a47ff1820` and the 6,144-byte extension `f3208999…`. Fourteen gate cases passed: one admission and thirteen refusals. See `VERIFICATION.json`.

The Rust reference methods were not recompiled here. This machine has no MSVC linker. The receipt bytes match the pin previously checked against those methods. Blood `check`, `test`, and `lint` were not run. No physical marker file was written, and no native node was started. The original fixture skips proof of work. This is not current Testnet 10 admission, public synchronization, or a wallet.

## Run

```sh
python3 -B blood-port/next-tn10-nonzero-append-gate/verify_append_gate.py \
  --reference /path/to/rusty-kaspa-2607c462
```

`--reference` is a checkout of Rusty Kaspa `2607c4629fe3eddad4e957247c6955358fc96e04` with the public Custom450 archive present. The script checks that archive digest before reading it. It does not download, sign, or open a socket.
