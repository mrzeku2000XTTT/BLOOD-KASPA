# Native watch-only HD public extended-key derivation

Source-only Blood 0.0.22 implementation of **public-only** BIP32 CKDpub, Kaspa Gen1 receive/change address derivation and an offline display CLI. It never accepts a private extended key, private scalar, seed, mnemonic, secret phrase, custody wallet or signing operation. There is no network, filesystem write, current balance, ownership verification, transaction admission or broadcast.

## Exact pinned behavior

Reference is Rusty Kaspa v2.3.0 [extended public key](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/bip32/src/xpublic_key.rs), [public group tweak and fingerprint](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/bip32/src/public_key.rs), [extended-key wire format](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/bip32/src/xkey.rs), [version prefixes](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/bip32/src/prefix.rs), [child number](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/bip32/src/child_number.rs), [address branch](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/bip32/src/address_type.rs), [Gen1 address derivation](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/keys/src/derivation/gen1/hd.rs) and [Go single-wallet compatibility public fixture](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/compat/gen1.rs). A [core public root xpub fixture](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/tests/keys.rs) is also checked. Exact source SHA-256 hashes are in fixture-manifest.json. Only explicit upstream public xpub/kpub/ktub and expected addresses are extracted from those public fixtures; no private test data or seed material is copied or processed as keys.

Native Blood implements 78-byte canonical extended-public-key Base58Check serialization (four-byte version, depth, parent fingerprint, BE child index, 32-byte public chain code, compressed SEC1 public key) with double SHA256 checksum. Six explicitly allowlisted upstream public prefixes kpub, ktub, xpub, tpub, ypub and zpub round-trip and can be explicitly re-encoded through the typed API. Other versions are refused. This is an explicit version allowlist, not the upstream generic acceptance of arbitrary pub/tub versions. Root metadata requires zero parent fingerprint and child number at depth zero; malformed checksum, point tag/curve position, noncanonical encoding or metadata fails closed.

A non-hardened child uses HMAC-SHA512(public chain code, compressed public key || BE child number), the left half as the public group tweak and right half as child public chain code, then computes child public point Q + tweak·G. Parent fingerprint is exact first four bytes of RIPEMD160(SHA256(compressed public key)); the new bounded one-block RIPEMD160 helper supports the 32-byte preimage and verifies standard public hash known-answer vectors. The stage reuses the exact earlier verified public secp256k1 point/Jacobian/combined multiplication math and address codec with explicit private visibility. No signing or private scalar input/output path is exposed. Invalid group tweak/infinity, impossible child/depth or hardened child fails rather than silently choosing another index.

Typed API:
- parse / inspect / serialize / encode_public: canonical public extended keys and read-only metadata; ExtendedPub fields are sealed.
- derive / derive_path: non-hardened relative public derivation only, maximum 16 steps, maximum depth 255; child index must be below 2^31.
- address / derive_address: explicit Kaspa address prefix and Schnorr x-only or ECDSA compressed public-key style. Prefix selection is display only, not evidence of network state or account ownership.
- account_address: Gen1 receive branch 0 or change branch 1, optionally a public cosigner subtree before the branch, then non-hardened index. This does not construct a multisig script or sign.
- account_range: up to 64 deterministic receive or change public addresses without crossing into hardened range.

The prior source packages remain untouched; only public group/address math is staged from exact pinned source. Public extended keys and child addresses are watch-only and linkable; treat real users' xpubs as privacy-sensitive even though they are not spending secrets. This package contains public upstream reference keys only.

## CLI

    derive XPUB RELATIVE_PATH_OR_DOT NETWORK schnorr|ecdsa
    account XPUB receive|change INDEX NETWORK schnorr|ecdsa [COSIGNER_OR_none]
    range XPUB receive|change START COUNT NETWORK schnorr|ecdsa

NETWORK is mainnet, testnet, devnet or simnet; testnet names share only the address prefix, not a verified chain. Relative path is for example 0/1, or . for the supplied public key itself. Hardened notation, leading-zero ambiguity, absolute-path claims, unrecognized network/mode and unknown commands are refused. JSON outputs exact public extended key, compressed child public key, metadata and display address with watchOnly=true, ownershipVerified=false, signingAvailable=false and currentBalance=null. Package manifest allows only Env/Stdio; no network or filesystem capability is requested. No "sign", "import-private" or "current" command.

## Verification / reproduce

The independent Python oracle uses public arithmetic, SHA/HMAC/RIPEMD and canonical encoding, then compares actual pinned Kaspa SDK testnet receive-1 and Go-compat mainnet receive-0 address positives. Nineteen public fixture path cases include two official expected addresses, original public root xpub, public receive/change, explicit cosigner and network/address modes, max non-hardened index and exact extended-key chain/fingerprint metadata. Native Blood matches the independent oracle, not just displayed address strings.

Use pinned Blood 0.0.22, LLVM/Clang 19 and Python 3 (with RIPEMD160 support), exact public corpus:

    python3 blood-port/cli-replay/fetch_public_corpus.py
    TMPDIR=/path/to/isolated/disk-workspace blood-port/wallet-hd-public/test.sh

The runner checks exact public oracle/source provenance, stages nine Blood source/manifests, checks/lints, VM and native release tests, external privacy probes and actual native CLI subprocesses. One initial full two-step CKDpub VM attempt reached the current compiler 64 MiB VM byte cap; a single exact SDK child from its independently derived public branch key passes in VM, and the full multi-step paths/ranges pass native. No claim of arbitrary full wallet, side-channel-hardened secret arithmetic, real current balances, signing, custody or wallet synchronization. Public arithmetic is variable-time and only used with public-derived values.
