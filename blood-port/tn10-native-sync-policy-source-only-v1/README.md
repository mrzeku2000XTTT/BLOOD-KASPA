# TN10 native sync policy - source only

This isolated predicate is not wired to RPC or a daemon. Actual synced
status must remain false until a real same-generation owner supplies
authenticated inputs and integration is independently reviewed.

SyncEvidence carries network, time, sink, peer status and three proposed
stability flags. Missing sink, anticone, UTXO or SMT data fails closed.
Peer status is required on Mainnet and Testnet10. Callers must authenticate
all values from one sealed generation; this function does not prove provenance
or atomicity.

The deadline is expected difficulty window duration in ms divided by four,
added to the sink timestamp with saturation. The comparison is strict:
now_ms < deadline. A future timestamp can pass this mathematical test.
Devnet and Simnet bypass the peer requirement.

Reference: rusty-kaspa 2607c4629fe3eddad4e957247c6955358fc96e04,
mining is_sink_recent_and_connected and RPC GetSyncStatus.
The latter also negates transitional IBD. The proposed anticone/UTXO/SMT
gates have NOT been proven equivalent to that predicate; no exact RPC parity
is claimed.

Exploratory check was clean and 6 VM tests passed in an unqualified scope. Native
and qualified tests remain UNRUN. No node runtime, live network, durable generation
or sync proof is claimed. Independent review remains required.
