# Fork activation

Pinned Rusty Kaspa v2.3.0 `ForkActivation` in `consensus/core/src/config/params.rs` at commit `2607c4629fe3eddad4e957247c6955358fc96e04`.

Score 0 means always. Score 18446744073709551615 means never, except when the current score is that same value.

`fork_is_active` is current >= activation. 0 and 0 is true. 100 and 99 is false. 100 and 100 is true. 18446744073709551615 and 18446744073709551614 is false.

`fork_delayed_by` leaves 0 unchanged and leaves 18446744073709551615 unchanged. Otherwise a delta past the remaining distance returns 18446744073709551615. 100 and 50 is 150. 18446744073709551614 and 5 is 18446744073709551615.

`fork_early_by` leaves 0 unchanged and leaves 18446744073709551615 unchanged. Otherwise a delta past the activation score returns 0. 100 and 40 is 60. 3 and 5 is 0.

`fork_within_from_activation` is false when activation is 0 and false when current is below activation. Activation 100, current 100, range 10 is true. Activation 100, current 109, range 10 is true. Activation 100, current 110, range 10 is false. Activation 100, current 100, range 0 is false. Activation 100, current 99, range 10 is false. Activation 18446744073709551615, current 18446744073709551615, range 1 is true.

`fork_distance_before_activation` is none when current has reached activation. Activation 100, current 90, range 10 is none. Activation 100, current 90, range 11 is 10. Activation 100, current 99, range 2 is 1. Activation 50, current 50, range 100 is none. Activation 10, current 0, range 18446744073709551615 is 10.

This does not activate a live network and does not admit a block.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
