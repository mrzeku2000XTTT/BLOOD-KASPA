# Configured RPC composition (source only)

Joint source ledger for the reviewed successors on configured41 base pure 475 / native 476 at main `379d47baf12c2ca2e4471354596e6ccdef1a80c3`.

- `successor/dual/state.blood` is PR 217 head `7564681b28a70239343c7639f18e41177a12ae73` unchanged.
- `successor/rpc-lab/protocol.blood` is PR 227 head `4c80a965e3354687409e532afdda2fdfa9a57699` unchanged.
- Prior tests `connections_tests.blood` and `no_utxo_index_tests.blood` are copied byte-for-byte.
- `cross_route_tests.blood` is the only new test. It calls `rpc` and `rpc_phase`, which delegate through `kaspa.rpc_parity.dispatch` to `kaspa.rpc_lab.dispatch`.

Idle probe still allows only 1016 and 1094. Method 1102 and the five no-index methods stay unsupported on that probe. An Active roster returns one GetConnections peer and the five typed no-index errors for id 0 and id 4, plus the old GetInfo and DAA replies. After Active then Closed, the count is empty and the probe refuses again.

Canonical files and PRs 217 and 227 are not edited. No compiler, stage, generator, fixture run, network, or runtime was used. Tests are UNRUN.
