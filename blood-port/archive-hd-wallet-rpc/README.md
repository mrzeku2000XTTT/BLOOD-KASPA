# Root-pinned native archival watch-only HD wallet RPC

This extends the previously verified custom archival wallet service with a **read-only public extended-key address range query**. Both earlier implementations are reused: the exact public-only HD derivation/validation from wallet-hd-public and the real root-pinned native address index, durable storage reopening, and official Blood HTTP/2/gRPC transport from archive-wallet-rpc. No prior source package is changed and no expensive full 5,000-row replay is duplicated. It uses the existing exact original public row4996/5000 sealed-state and durable fixture proofs, not fabricated prestate.

No private keys, signing, seed or mnemonic, custody, current balances, current virtual state, live submission, or external network. The previous separate current Kaspa RPC contract remains unchanged.

## Backward-compatible custom historical service

The existing explicitly archival service path remains:

    /blood.archive.v1.WalletArchive/Query

The extended schema is archive_wallet.proto: the original request/response fields are unchanged. A new ArchiveRequest oneof hd_range (field 7) contains:

- extended_public_key (string): a valid known public-only extended key from the prior HD implementation. The service does not import a custody wallet, log or echo the extended key or public chain code.
- branch (RECEIVE=0 or CHANGE=1): the relative Gen1 non-hardened branch.
- start (u32) and count (u32): non-hardened range, count 1–64, last index <2^31. Invalid/depth/hardened inputs refuse.
- ecdsa (bool): false yields the prior Kaspa Schnorr x-only public address; true yields compressed SEC1 ECDSA display address.

The request still requires the actual original archive row and 32-byte UTXO root. The existing dispatch first checks row, root and archival scope **before semantic extended-key parsing or derivation**. The new HD result (field 14) includes branch, start/count, address style, exact index/address, derived compressed public key, raw historical sompi and output count for every child, watch_only=true, ownership_verified=false and address_prefix="kaspadev". This is a fixed original Devnet archival display prefix, not inferred current chain identity from an xpub prefix. Response envelope has the unchanged original row/root/block/header DAA/raw complete-state count and amount, historical_only=true, current_balance_available=false and current_authority=false. Protobuf canonical false/zero fields omit by default; the flags and numeric semantics are explicit in the schema. No balance is available for the current node.

The native server is the exact prior read-only localhost ephemeral server. It verifies the stored original root at startup, before each connection and on closing. Every request is tied to the immutable authentic snapshot, not a stale-root fallback. A change in the active archive while waiting causes refusal before reply. All inherited transport bounds remain, including 4,096-byte request/65,536-byte reply, eight requests per stream, at most six connections per owned process; invalid/malformed queries fail gRPC 3, wrong root/row fails 9, normal current protowire route fails 12, limits use 8. The private HD query helpers cannot be used as a separate state authority issuer. The package never creates or mutates archived state.

## Actual results, exact historical absence

The original fixture archive has 6,816 UTXOs at 4996 (219,559,999,999,996 raw sompi) and 6,820 at 5000 (219,735,999,999,998 raw sompi). All original complete rows belong to one authentic script bucket, proven by the earlier archived index manifest. The upstream public test extended keys are unrelated watch addresses. The independent public CKDpub oracle derives their exact public child keys/addresses, independently compares each resulting script with that complete original source script, and proves **absence**, not a generic default zero or invented matching parent. The actual native query looks up each of those addresses in the verified original archive. Thus derived historical values are zero only after proven root and lookup. No matching nonzero HD-derived balance is claimed; direct existing nonzero archived address queries in the very same live streams are an explicit control against a zero-filled fake service.

The six independent exact HD range fixtures contain 76 derived address/lookups (receive/change, ECDSA and Schnorr, public root and account xpubs, maximal non-hardened child index and 64-address range), including the former official SDK testnet public receive key re-encoded only as Devnet for this archive. The genuine source original roots and the public test vectors remain pinned. A distinct OS-process restart repeats the exact 64-address range at the original 5000 root, so the native live test performs 140 exact derived address lookups in total. Each result matches independent protoc-encoded expected bytes, not just counts. Existing archived direct nonzero balances are unchanged.

The old independent native live RPC suite is also rerun against the updated binary; the previous summary, balances, page cursors, bounded malformed and current-route refusal behavior, separate-process restart and changed-root-while-waiting refusal all remain verified. This is not a current node HD wallet, not a drop-in official Kaspa wallet RPC, not a claim of real user's wallet ownership or funds, and no persistent current address index or new live admission is implemented.

## Reproduce

Use pinned Blood 0.0.22, LLVM/Clang 19 native toolchain, Python 3, official protoc 3.13, curl HTTP/2 and isolated Linux user/network/PID namespace support. Exact prior public source/fixtures:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    python3 blood-port/historical-indexed-state-replay/materialize.py
    TMPDIR=/path/to/isolated/disk-workspace blood-port/archive-hd-wallet-rpc/test.sh

The runner reproduces the exact prior small original fixture provisioner and archive service, stages existing exact public HD source and new historical extension, and verifies 353 staged source fingerprints. It runs independent oracle, VM/native compiler tests, external privacy probes and both new and old live native HTTP/2 tests in fresh loopback-only namespaces. KEEP_WORKSPACE=1 retains the isolated test build. Actual native service command remains serve-archive PREFIX ROW ROOT_HEX CONNECTIONS, with the same original-root restrictions. Schema files and fixtures contain upstream public extended keys only; no private keys or executable binaries are included.
