# Source-only recovery checkpoint

The cloud executor reset after local native verification, before those source/receipt packages could be published. The last complete published milestone remains **19/100** at `5cdc6f51ea2a25f5a4721787d5d924786bf02167`. These recovered files are a partial source snapshot, not a completed release or a new score. Prior agent-reported test results survive in the project timeline, but original receipts are absent and must be regenerated on a recovered toolchain.

No runtime modules are changed, no current-state or synchronization claim is made. Recover into the canonical module only with its independent verification and exact source/fixture provenance.

| File | SHA-256 |
|---|---|
| `acquire/next-tn10-relay-orphan-progression/package.blood` | `8485de1eaa380a387e75ad7d5b3adb025540d2eb9cf539b32658eb92e127908a` |
| `acquire/next-tn10-relay-orphan-progression/relay.blood` | `8a324a741fb16fdd2e2d7530ad4e26fdf3abe5d6944c4faac56ee25128fbdbf9` |
| `validation/next-tn10-covenant-authorization-context/authorization.blood` | `83b41b0ec9264af83e6b3caf68fd9496f3e74f7c0b93efc966844df6580b619e` |
| `validation/next-tn10-covenant-authorization-context/package.blood` | `79ea016fd5d1e57f9cfa5912718eff811db2206a536712c6e8f76a949d2e547b` |
| `validation/next-tn10-covenant-script-context/overlay.py` | `f3f0a23708e876cdb889895a2c597108cb54107eb96a2cca2a880bccb1d2c4f6` |
| `validation/next-tn10-covenant-script-context/package.blood` | `a06d7da1453d90adba222e6a60c65db7e938c80b20846595044e25a13d6bd5da` |
| `validation/next-tn10-covenant-sighash-context/context.blood` | `9105ebe7032d419bfb4aab5478aa6bc2305f8a06fda3f78f09e4dfa474828911` |
| `validation/next-tn10-covenant-sighash-context/package.blood` | `57fdeed9de6fbc672c34e7a3b11a504e360bd2777317d9dfe581d9d8f1e6ee6c` |
| `reachability/next-tn10-candidate-pipeline-binding/join.blood` | `db799b98773ba02049ddf2b2a9a0788d52a3d632dbaa9b9e3ce3ce14978d7eda` |
| `reachability/next-tn10-status-transition-review/review.blood` | `bd36762d1299a8fa25c358b1300ae0920c1a5733753a1dadfe8e52dd421633dd` |

Known exact original production source digests match the retained reports for relay, candidate pipeline, status transition, covenant authorization and covenant SigHash. Overlay and package files also recovered; independent clean builds and new verification receipts are required.
