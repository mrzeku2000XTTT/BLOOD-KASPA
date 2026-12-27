#!/usr/bin/env bash
# Prepared scratch only; Rust1.85.1 pinned std; no cargo/network.
# Equivalent cfg feature union to successful alloc-exact run; clean
# single compilation path here (no earlier exploratory intermediates).
set -euo pipefail
W=$(realpath "$1");R=$(realpath "$2")
export RUSTC="$R" TARGET=x86_64-unknown-linux-gnu HOST=x86_64-unknown-linux-gnu CARGO_ENCODED_RUSTFLAGS=
c=(-C opt-level=1 -C debuginfo=0 -C codegen-units=1 -C metadata=row211allocexact --cap-lints allow -L dependency="$W/build" --out-dir "$W/build")
disk(){
 test "$(df -Pk "$W"|tail -1|awk '{print $4}')" -ge 1205863
 test "$(du -sk "$W"|awk '{print $1}')" -lt 47000
}
r(){
 local name=$1 vers=$2 edi=$3 ty=$4 path=$5
 shift 5;disk
 "$R" --crate-name "$name" --crate-type "$ty" --edition="$edi" "${c[@]}" "$@" "$W/src/$path-$vers/src/lib.rs"
}
# Actual stable rustc1.85 proc-macro build config (wrap_proc_macro,
# unstable proc_macro_span cfg off), default crate features from lock.
r unicode_ident 1.0.13 2018 rlib unicode-ident
r proc_macro2 1.0.103 2021 rlib proc-macro2 --cfg 'feature="proc-macro"' --cfg wrap_proc_macro --extern unicode_ident="$W/build/libunicode_ident.rlib"
r quote 1.0.42 2018 rlib quote --cfg 'feature="proc-macro"' --extern proc_macro2="$W/build/libproc_macro2.rlib"
r syn 2.0.110 2021 rlib syn --cfg 'feature="derive"' --cfg 'feature="clone-impls"' --cfg 'feature="parsing"' --cfg 'feature="printing"' --cfg 'feature="proc-macro"' --extern proc_macro2="$W/build/libproc_macro2.rlib" --extern quote="$W/build/libquote.rlib" --extern unicode_ident="$W/build/libunicode_ident.rlib"
export CARGO_PKG_VERSION_PATCH=228
r serde_derive 1.0.228 2021 proc-macro serde_derive -C strip=symbols --extern proc_macro2="$W/build/libproc_macro2.rlib" --extern quote="$W/build/libquote.rlib" --extern syn="$W/build/libsyn.rlib"
bs(){
 local n="$1";mkdir "$W/build/$n-out";export OUT_DIR="$W/build/$n-out"
 "$R" --edition=2021 --cap-lints allow -C opt-level=1 -C strip=symbols "$W/src/$n-1.0.228/build.rs" -o "$W/build/$n-build"
 (cd "$W/src/$n-1.0.228";"$W/build/$n-build") > "$W/build/$n-cfg.txt"
}
bs serde_core
r serde_core 1.0.228 2021 rlib serde_core --cfg 'feature="std"' --cfg 'feature="alloc"' --cfg 'feature="rc"' --cfg 'feature="result"'
bs serde
r serde 1.0.228 2021 rlib serde --cfg if_docsrs_then_no_serde_core --cfg 'feature="std"' --cfg 'feature="alloc"' --cfg 'feature="rc"' --cfg 'feature="derive"' --cfg 'feature="serde_derive"' --extern serde_core="$W/build/libserde_core.rlib" --extern serde_derive="$W/build/libserde_derive.so"
r bincode 1.3.3 2015 rlib bincode --extern serde="$W/build/libserde.rlib"
disk
"$R" --crate-name row211_reference --edition=2021 -C opt-level=1 -C debuginfo=0 -C codegen-units=1 -C strip=symbols -L dependency="$W/build" --extern serde="$W/build/libserde.rlib" --extern bincode="$W/build/libbincode.rlib" "$W/adapter.rs" -o "$W/reference"
"$W/reference" > "$W/raw-reference.txt"
