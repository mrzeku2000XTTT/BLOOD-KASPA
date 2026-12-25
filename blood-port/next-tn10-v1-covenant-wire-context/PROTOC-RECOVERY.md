# Offline verification tool: protoc 3.21.12

The fresh tests used libprotoc 3.21.12 from the authenticated Debian trixie/main amd64 index, package version 3.21.12-11+deb13u1. Download these exact packages using an already authenticated Debian trixie apt index. Do not install system-global or run package scripts. Check all SHA256 values before extracting.

| Package | SHA256 |
|---|---|
| protobuf-compiler_3.21.12-11+deb13u1_amd64.deb | 62c6085aeeb8cbcb16747fcf7170aaddcff344874a3aa60a272e423cbeb89b3a |
| libprotoc32t64_3.21.12-11+deb13u1_amd64.deb | 8a96715498f10f8e166411248164448c9a892fa1d5b25f1e02a93ea668fa72aa |
| libprotobuf32t64_3.21.12-11+deb13u1_amd64.deb | 38c43ec79a043d2b2659fed321725049a7e457096a66691cf6eb0d3a1a8f0e85 |

    apt-get download protobuf-compiler=3.21.12-11+deb13u1 libprotoc32t64=3.21.12-11+deb13u1 libprotobuf32t64=3.21.12-11+deb13u1
    # Compare all three sha256sum results to the authenticated index and values above.
    mkdir isolated-sysroot
    for package in *.deb; do dpkg-deb -x "$package" isolated-sysroot; done
    LD_LIBRARY_PATH="$PWD/isolated-sysroot/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH" "$PWD/isolated-sysroot/usr/bin/protoc" --version

For the actual fresh run, all package checksums matched and the standalone extracted executable printed "libprotoc 3.21.12". An isolated native runtime library path was used alongside the restored Debian Clang/LLD sysroot. Do not blindly extract other .deb files; run the commands in a temporary folder containing only the three verified packages. The tool is for offline oracle verification, not a Blood node runtime dependency.
