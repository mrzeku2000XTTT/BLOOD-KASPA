# Archival GetBlock full-header response

A local Blood service for one official `GetBlock` round-trip. It serves two
genuine 61-level archival headers and refuses every other id. The header hash
is `kaspa.hash.header_hash`. The response bytes are checked by the existing
`kaspa_rpc_header_adapter` package, whose files match commit `c0634924948e38f2552450d5f92eb64ac3408e6a`.

The records are the public control header `395c91a2…` and corpus header
`8fd74661…` already proven by that adapter. The one-level point `640d362f…`
and parent `1d2aa58b…` do not rehash to their declared ids, so they are not
served. Dropping the control header's last parent level recomputes
`64ab13e9…` and is not served either. No parent level is invented.

`current_adoption_allowed` and `live_sync_enabled` are false. This process
binds `127.0.0.1` on an ephemeral port and speaks
`/protowire.RPC/MessageStream`. It is not the genesis laboratory, not a
public peer, and not a live node. The genesis laboratory remains genesis-only
and its 4 KiB message cap cannot hold these headers. This service accepts a
4 KiB request and a 16 KiB response.

`includeTransactions=true` returns an RPC error. GetBlocks and every other
method are refused. Rust is not linked.

```text
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

Native release needs the Visual C++ x64 environment and `BLOOD_CC` pointed
at clang. `verify.py` uses `BLOOD_EXE` when set, otherwise `blood` on `PATH`.
The native run also builds the service and exchanges the reference bytes on
a local socket.
