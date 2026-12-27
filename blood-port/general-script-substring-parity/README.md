# Contextual interpreter: substring rejection parity

Grok's isolated PR [#55](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/55) identified the correct order of the v2.3.0 substring checks. This applies that ordering in an isolated staging of the **real contextual Blood interpreter**, not the status-only helper.

Pinned upstream: [txscript opcodes, substring](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/crypto/txscript/src/opcodes/mod.rs#L196-L205). An inverted interval fails first. A span above 1,000,000 fails as an element-size violation. For spans within that limit the actual slice must exist. When a real valid slice exceeds the separately imposed local ceiling, the staged interpreter still refuses before copying. This does not make more input acceptable, lift the lab memory limit, or authorize current-network state.

The previous bounded interpreter used its 131,072-byte allocation ceiling before checking the slice or one-million-byte consensus maximum. The revision returns the protocol-specific rejection when known, rather than mislabeling it as a local resource refusal. It does not adopt PR #55's empty-vector-on-error shortcut.

Run with Blood 0.0.22 from the repository root:

    bash blood-port/general-script-substring-parity/test.sh

The script uses fresh directories for each engine, immutable pinned base source, no remote access and no wallet. Three new tests enter via execute_input. They cover a span between the limits outside the actual data, a span above the protocol maximum, a valid slice and an inverted interval. The older public script fixture still maps the explicit element error to its expected PUSH_SIZE label; direct new assertions check the precise typed result. The VM and release-native suites include existing upstream vectors; native also includes the preexisting native-only fixture.

This is a review candidate, not daemon integration. The archived general interpreter remains unchanged. Both main's chain-sequence overlay and Ivy's covenant overlay pin that exact historical source. Layer this change on their composed successor and rerun both suites before adopting it there. No keys, balances, peer connections, current-chain state or pruning authority are involved.

Independent architect rerun in a fresh network/PID namespace: 193/193 VM, 194/194 native release (three new contextual tests), all original suites retained. Exact source ledger checks every staged dependency.
