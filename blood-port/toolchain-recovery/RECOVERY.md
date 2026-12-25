# Reproducible verified Linux x86-64 toolchain recovery

Recovery of the originally used Blood v0.0.22, Debian LLVM/Clang/LLD 19.1.7, and Rust 1.95.0 succeeded after an executor reset. The local recovered files were downloaded from official public distribution sources, cryptographically checked before extraction, and never installed system-wide.

## Immutable references and digests

Blood official v0.0.22 release at anomalyco/blood commit 0d07ddcf89721ce27cff19f8a346029fc0f28937. Linux x86-64 asset 932567813 (132112845 bytes): SHA256 f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b. Official release SHA256SUMS.txt asset 932567964: SHA256 2f390491c65fba7e82cec9e2d680a1e6ef62ddf54d19ce5fdf1f4ad56272b083; exact package entry independently matched release API digest. Extracted blood executable SHA256 00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88, blood-dev a8ea53a0c2af9b3bb3385024271868fcde0d987fe3d4a447155992817a1fb92c. 86 safe archive members.

Debian amd64 trixie authenticated APT signed InRelease index (using Debian archive keyring), observed InRelease SHA256 bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870 and extracted Packages index SHA256 2efd6103f013081f8118f4c9f228739bc97bff2e4e1de496f80458c7e72a24ac at recovery. The moving distribution index is not a timeless immutable digest; use authenticated APT and the exact version **1:19.1.7-3+b1**, then verify each package's hash against the signed index and these frozen exact package hashes. If an exact version is no longer available, stop and recover its authenticated official Debian snapshot.

| Package | SHA256 |
|---|---|
| clang-19 | bbb74458d782b7792b61b0eed92746df5e6d033778c045cf8c2b3835b7c4efc4 |
| lld-19 | 756a805e8811d527dd2b5417f016c9342b8631fa9c1ddcd56265c13ae33bf3a4 |
| libllvm19 | db0d614d61345ca710fb73e75105f1ec6e38898fa7b3aa99fa7eb7d8b0a11d57 |
| libclang-cpp19 | a7d2b6df51050834f6ea5c0d5e34869c2298b0bcdaa91eff17ba3db2cd545c47 |
| libclang1-19 | 4e7e2a5fe236e280d32fb529350b3c1cfd9410a964629a57ea079a314c45d7a3 |
| libclang-common-19-dev | 4018e40e2d4144fe38c45822e68cca63c1bf6c7872c3073ebb262ad4b2f9b8bc |
| llvm-19-linker-tools | 874a0a5cde797cda3e94e9310a0a9958608f526f177637414a8ce9620c804818 |
| libclang-rt-19-dev | 0c03a0a8fa37228e2de6c36d02ff0806643885c515a8137d1bcd22e248497cd6 |

Rust official 1.95.0 2026-04-16 release distribution manifest SHA256 821ff14e4c4a1cbe1e8915f35aff0a3fbbdf8d293ad48ab8f31e3b0440c581f9. Exact rustc Linux x86_64 GNU tar.xz SHA256 8426a3d170a5879f5682f5fbdd024a1779b3951e7baba685af2d6dc32a6dfc15; rust-std tar.xz SHA256 047ea7098803d3500fa1072e9cee5392697e21525559e4458128a2bf874aa382. Safe 70 and 81 archive members; copy only component payload, not installer. Extracted rustc SHA256 bff349e72704ff70bc08a234a3847338e797065bbedde5e556808bc87b7bf7c6.

## Reproduction

Use script `bash recover.sh /your/empty/local/toolchains` with network access to official sources, Python 3.12+ (safe tar data filter), curl, authenticated APT package tools, Debian keyring, dpkg-deb, system C headers/linker runtime, and adequate disk. No root or system-global install; script explicitly creates a private APT list/cache/config and uses only apt download plus dpkg-deb extraction. No sudo, install scripts, secret material or user files. It fails closed on SHA mismatch. Packages may be cached in your chosen durable directory.

Observed original actual recovery smoke:
- blood 0.0.22 (#22a8a91f, store vintage #97d9c993)
- Debian clang version 19.1.7 (3+b1); Debian LLD 19.1.7 (compatible with GNU linkers)
- Tiny C program compiled and linked using clang -fuse-ld=lld: stdout "verified local clang/lld"
- Blood check OK; VM 1/1, native release 1/1 (isolated arithmetic assertion)
- rustc 1.95.0 (59807616e 2026-04-14); actual compiled smoke stdout "Rust 1.95 smoke ok"

Script assembled from the successfully executed recovery commands. This combined reproducibility wrapper itself has not rerun every download; the verified installed compiler binaries and individual smoke commands actually executed successfully.
