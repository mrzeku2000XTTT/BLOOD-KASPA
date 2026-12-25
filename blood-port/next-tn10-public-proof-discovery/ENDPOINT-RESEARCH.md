# Follow-up: explicitly published current TN10 peer endpoint availability

Read-only investigation on 2026-12-25, after the already recorded single bounded OS DNS resolution per pinned official TN10 seed returned temporary EAI_AGAIN. No repeated direct DNS lookup, peer dial, node scan, or probing an address was attempted.

| Source | Observed result |
|---|---|
| https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs | Exact official TN10 seed hostnames, not individual peer literals. |
| https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/network.rs | Official TN10 default P2P port 16211. |
| https://github.com/kaspanet/rusty-kaspa/blob/master/docs/testnet10-transition.md | Official operator setup, no fixed public current TN10 peer. |
| https://nodes-tn10.kaspa.ws/ | Actual browser and search-accessible public node map displayed Nodes, Seedable and version N/A. Map Lookup was not used. |
| https://tn10.kaspa.stream/nodes | Actual browser linked public node listing displayed "Found 0 public nodes"; an observation of this listing only, not a conclusion about the network. |
| Google's public DNS-over-HTTPS record pages for the three exact seed names | Public web-search fetch could not access these pages; no DNS values or TTLs were obtained. |
| https://github.com/kaspanet/rusty-kaspa/issues/1134 | Operator's historical diagnostic mentioned a stalled peer address months earlier, not an explicitly offered, currently verified peer endpoint; excluded. |
| https://github.com/kaspanet/rusty-kaspa/issues/1076 | Distinguishes REST and public resolver RPC; no P2P endpoint permission or verified current literal. |

Verified blocker: no eligible fresh **numerical** public TN10 peer endpoint emerged from the approved discovery sources. Neither DNS temporary error nor the directory's zero result proves the absence of real peers. No alternate endpoint was guessed from REST or wRPC hostnames, no archived incidental peer identity/address was treated as an operator's invitation. The next genuine non-genesis proof fetch still needs a fresh authoritative public discovery result or an explicitly supplied and approved operator endpoint, infrastructure capable of safe proof acquisition, and independent consensus authentication. The native Blood proof transport has independently interoperated with the genuine isolated reference configured-genesis proof; this work does not change that scope.

