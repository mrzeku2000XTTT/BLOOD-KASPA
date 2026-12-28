# Notification registration boundary

Test-only overlay for BK-GROK-014-TEST. It does not edit PR 182. Head `b461b19b9febc04128c9b36da6df72129b669954` and manifest `8fa4d41ae534a4ea91dd0d8c0c917bb13ba2a3eae2b20be453783d5a93727b4f` stay unchanged.

`stage.py` copies the five `rpc-parity` files from that head after checking `PINS.json`, then adds `notify_boundary_tests.blood`. The 12 shape cases in `notify_state_tests.blood` are copied as bytes.

The added test starts from the reduced shape produced by `242,63,0`. It then requires `notify_prepare` to refuse `168,6,4,242,63,2,8,1` and `168,6,1,250,62,0`.

Already present, so not added again:

- Idle BlockAdded `250,62,0` is unsupported in `vm archive notification control refuses whole malformed unsupported and oversized batches`.
- Command value 2 is refused in `vm private strict subscription control parser deliberately refuses unknown commands and ambiguous fields`.
- The original reduced-to-all mutation order is `vm original virtual subscription all 12 command-scope transitions`.
- Pending overflow, disconnect, stale path, and no replay after Stop are named in the native notification tests. No post-commit unknown fixture exists, so none was added.

No compiler, VM, or native run is claimed. `stage.py` takes the repo path and an output directory. It does not write into PR 182.
