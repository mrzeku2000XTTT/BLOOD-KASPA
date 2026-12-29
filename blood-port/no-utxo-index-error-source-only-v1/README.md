# No-UTXO-index typed error successor (source only)

Versioned successor of `blood-port/tn10-configured-native-daa-verified/overlay/rpc-lab/protocol.blood`, git blob `e301a28d141a2f7b6c1c9b95570ec447646b6190`, content sha256 `a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b`, on main `c1dd5236b1f83c3b71bd510d648fd894b9e507e1`.

The canonical rpc-lab protocol is not modified. `successor/protocol.blood` is that owner plus the empty-default refusal for five methods. No UTXO index is created.

- Empty payloads for fields 1052, 1120, 1122, 1079, and 1086 return response field+1.
- The payload is the existing `make_error` text `Method unavailable. Run the node with the --utxoindex argument.` on field 1000.
- A nonempty payload for those fields stays `Unsupported`.
- Malformed outer envelopes stay `Malformed`. Ping 1088, empty DAA 1096, and other writes stay as they were.
- The pre-peer allowlist and `dual/state.blood` are not in this successor.

No compiler, stage, generator, download, network, or runtime was used. Tests are source only and UNRUN.
