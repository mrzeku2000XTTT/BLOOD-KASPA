# Regression: what a wallet can claim when its local node restarts

Start with an empty private test directory. The actual native Blood node initializes
the known Testnet 10 genesis and ingests its pinned public generation-6 fixture.
Neither action establishes the current virtual UTXO set. A separate native Blood
wallet process reads the same persisted state while the node is running, after it
has been killed, after an ordinary restart is refused, and during and after explicit
recovery. Across these transitions, wallet status must follow the node's actual
lifecycle and never report a current balance, including a numeric zero.

No new synchronization, funds, P2P session, live RPC endpoint, current
checkpoint, or signer is provided. The node here is the project's canonical
**offline lifecycle node CLI**, not the separate unified P2P/RPC server.
Python drives the two production Blood binaries and checks their outputs; it
does not implement the node or wallet or generate responses.

## Reproduce

Use Linux, Git, Python 3.10+, Bash, the pinned Blood 0.0.22 compiler, the native
LLVM/Clang toolchain and the existing SHA-pinned public fixture corpus. The test
does not fetch anything. Work is isolated in a fresh temporary directory and the
two release compilations run serially. It snapshots committed source at HEAD;
the harness itself can be invoked from the reviewed working tree.

    export BLOOD=/path/to/blood
    export PATH=/path/to/llvm-19/bin:$PATH
    # Required if the pinned public corpus is hydrated in a second checkout:
    export KASPA_PUBLIC_CORPUS_ROOT=/path/to/hydrated/kaspa-checkout
    bash blood-port/next-runtime-integration/test.sh

If both CLIs are already built from the same reviewed sources, the lifecycle
checks alone can run as follows. The last argument must be a **new** private
test directory (the verifier refuses to use an existing directory).

    python3 blood-port/next-runtime-integration/verify.py \
      /path/to/blood-tn10-node /path/to/blood-wallet-readonly \
      blood-port /path/to/new-private-test-dir

The external marker oracle is the adjacent `tn10-native-node/fixture-manifest.json`.
The public example address is from `wallet-readonly-cli/fixture-manifest.json`;
the fixture generator independently checks the pinned Rust wallet code and
original Kaspa SDK address vectors. This test measures native Blood-to-Blood
behavior across a real process boundary, not a fresh Rust-node parity run.
A canonical lifecycle transition is proved by agreement between the node, wallet,
and an independently precomputed marker digest. The verifier also fingerprints
persisted files before and after read-only calls.

## Observable contract

| Condition | Node status | Wallet status | Current address balance |
|---|---|---|---|
| Missing/unverifiable checkpoint | exit 2 (no JSON) | exit 2 (no JSON) | exit 2 (no JSON) |
| Verified genesis or partial recovered generation | exit 0 with current authority false | exit 0 with `UnavailableUnsynced` | exit 3 with `balance: null` |
| Node is killed in an open epoch | same dirty marker survives | same marker and non-current status | still exit 3 and null |
| Explicit recovery completes | new clean marker, same partial generation | new marker; still unsynced | still exit 3 and null |

A clean shutdown describes file lifecycle, not consensus or wallet readiness.
An empty genesis set does not mean the watched address has a zero balance today.
