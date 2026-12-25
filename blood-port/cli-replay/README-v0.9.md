# bloodkaspad 0.9.0-dev

Actual compiled Blood native Linux x86-64 CLI, not a Rust wrapper. Source under core-workspace. The v0.8 README and older binary checksum are historical; this ZIP contains the updated v0.9 binary. Run only in a compatible Linux/WSL environment after inspecting the source and verifying the checksum. No live node mode.

From archive root:

    ./bin/bloodkaspad --version
    ./bin/bloodkaspad --status
    ./bin/bloodkaspad --testnet --netsuffix=10 --offline-selftest
    python3 blood-port/cli-replay/smoke_cli.py bin/bloodkaspad
    python3 blood-port/cli-replay/replay_go_headers.py bin/bloodkaspad
    python3 blood-port/cli-replay/replay_go_bodies.py bin/bloodkaspad
    python3 blood-port/cli-replay/verify_pow_fixtures.py bin/bloodkaspad
    python3 blood-port/cli-replay/replay_ghostdag.py bin/bloodkaspad

The binary validates supplied data, refuses live startup and cannot sync. See VERIFICATION-v0.9.md for exact scope, checksums and limitations. Build from source with checksum verified Blood 0.0.22 and trusted Clang 19 or supported native compiler, using the v0.8 source build commands. The next goal is correct contextual consensus and UTXO state replay plus isolated transport, then a real TN10 node.
