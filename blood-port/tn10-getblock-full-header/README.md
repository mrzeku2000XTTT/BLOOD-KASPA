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

Use an LF checkout for the byte checks (on Windows, clone with
`git -c core.autocrlf=false clone <url>`). The source manifest uses
case-sensitive ordering of relative paths with forward slashes.
Run `python -B test_verify.py` for the verifier regression tests.

The first command only needs Python. For both engines put Blood 0.0.22 on
`PATH` or set `BLOOD_EXE` to its absolute path. Native verification requires
Clang on `PATH` or an explicit `BLOOD_CC`. On Windows use an x64 Visual C++
developer prompt. The runner can also initialize the default VS 2022 Build
Tools installation. The native service check uses only loopback.

The adapter check pins the SHA-256 of the manifest from the commit above
and recomputes its entire file list, excluding Python bytecode caches.
No Git history or separate fetch of PR #7 is required.
