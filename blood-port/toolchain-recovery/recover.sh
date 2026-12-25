#!/usr/bin/env bash
set -euo pipefail
root="$(realpath -m "${1:?Choose an empty writable local toolchain destination}")"
mkdir -p "$root"
test -z "$(ls -A "$root")" || { echo 'Destination must be empty'; exit 1; }
b="$root/blood"; d="$root/debian"; r="$root/rust"
mkdir -p "$b/install" "$d/sysroot" "$d/debs" "$d/apt/lists/partial" "$d/apt/cache/archives/partial" "$d/apt/empty" "$r/sysroot"
fetch(){ curl -fLsS --retry 1 --max-time 240 "$1" -o "$2"; }
verify(){ printf '%s  %s\n' "$1" "$2" | sha256sum -c -; }
extract_data(){
 python3 - "$1" "$2" <<'PY'
import pathlib,sys,tarfile
with tarfile.open(sys.argv[1]) as a:
 m=a.getmembers()
 for x in m:
  p=pathlib.PurePosixPath(x.name)
  assert not p.is_absolute() and '..' not in p.parts and not x.isdev()
 print('safe archive path checks:',len(m),'members')
 a.extractall(sys.argv[2],filter='data')
PY
}
fetch https://github.com/anomalyco/blood/releases/download/v0.0.22/SHA256SUMS.txt "$b/SHA256SUMS.txt"
verify 2f390491c65fba7e82cec9e2d680a1e6ef62ddf54d19ce5fdf1f4ad56272b083 "$b/SHA256SUMS.txt"
grep -Fx 'f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b  blood-0.0.22-linux-x86_64.tar.gz' "$b/SHA256SUMS.txt"
fetch https://github.com/anomalyco/blood/releases/download/v0.0.22/blood-0.0.22-linux-x86_64.tar.gz "$b/blood-0.0.22-linux-x86_64.tar.gz"
verify f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b "$b/blood-0.0.22-linux-x86_64.tar.gz"
extract_data "$b/blood-0.0.22-linux-x86_64.tar.gz" "$b/install"
verify 00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88 "$b/install/blood"
verify a8ea53a0c2af9b3bb3385024271868fcde0d987fe3d4a447155992817a1fb92c "$b/install/blood-dev"
printf '%s\n' 'deb [arch=amd64 signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main' > "$d/apt/sources.list"
touch "$d/apt/status"
cat > "$d/apt/apt.conf" <<EOF
Dir::Etc::sourcelist "$d/apt/sources.list";
Dir::Etc::sourceparts "$d/apt/empty";
Dir::Etc::parts "$d/apt/empty";
Dir::State::lists "$d/apt/lists";
Dir::State::status "$d/apt/status";
Dir::Cache "$d/apt/cache";
APT::Sandbox::User "$(id -un)";
Acquire::Languages "none";
APT::Get::List-Cleanup "false";
EOF
(
 export APT_CONFIG="$d/apt/apt.conf"
 /usr/bin/apt-get update
 cd "$d/debs"
 version='1:19.1.7-3+b1'
 declare -A pin=(
 [clang-19]=bbb74458d782b7792b61b0eed92746df5e6d033778c045cf8c2b3835b7c4efc4
 [lld-19]=756a805e8811d527dd2b5417f016c9342b8631fa9c1ddcd56265c13ae33bf3a4
 [libllvm19]=db0d614d61345ca710fb73e75105f1ec6e38898fa7b3aa99fa7eb7d8b0a11d57
 [libclang-cpp19]=a7d2b6df51050834f6ea5c0d5e34869c2298b0bcdaa91eff17ba3db2cd545c47
 [libclang1-19]=4e7e2a5fe236e280d32fb529350b3c1cfd9410a964629a57ea079a314c45d7a3
 [libclang-common-19-dev]=4018e40e2d4144fe38c45822e68cca63c1bf6c7872c3073ebb262ad4b2f9b8bc
 [llvm-19-linker-tools]=874a0a5cde797cda3e94e9310a0a9958608f526f177637414a8ce9620c804818
 [libclang-rt-19-dev]=0c03a0a8fa37228e2de6c36d02ff0806643885c515a8137d1bcd22e248497cd6
 )
 req=()
 for p in "${!pin[@]}"; do req+=("$p=$version"); done
 /usr/bin/apt-get download "${req[@]}"
 for p in "${!pin[@]}"; do
  f="$(find . -maxdepth 1 -type f -name "$p"_'*.deb' -print -quit)"
  test -n "$f"
  expected="$(/usr/bin/apt-cache show "$p=$version" | awk '/^SHA256: /{print $2;exit}')"
  test "$expected" = "${pin[$p]}"
  verify "${pin[$p]}" "$f"
  dpkg-deb --extract "$f" "$d/sysroot"
 done
)
fetch https://static.rust-lang.org/dist/channel-rust-1.95.0.toml.sha256 "$r/channel-rust-1.95.0.toml.sha256"
fetch https://static.rust-lang.org/dist/channel-rust-1.95.0.toml "$r/channel-rust-1.95.0.toml"
verify 821ff14e4c4a1cbe1e8915f35aff0a3fbbdf8d293ad48ab8f31e3b0440c581f9 "$r/channel-rust-1.95.0.toml"
(cd "$r"; sha256sum -c channel-rust-1.95.0.toml.sha256)
fetch https://static.rust-lang.org/dist/2026-04-16/rustc-1.95.0-x86_64-unknown-linux-gnu.tar.xz "$r/rustc-1.95.0-x86_64-unknown-linux-gnu.tar.xz"
fetch https://static.rust-lang.org/dist/2026-04-16/rust-std-1.95.0-x86_64-unknown-linux-gnu.tar.xz "$r/rust-std-1.95.0-x86_64-unknown-linux-gnu.tar.xz"
verify 8426a3d170a5879f5682f5fbdd024a1779b3951e7baba685af2d6dc32a6dfc15 "$r/rustc-1.95.0-x86_64-unknown-linux-gnu.tar.xz"
verify 047ea7098803d3500fa1072e9cee5392697e21525559e4458128a2bf874aa382 "$r/rust-std-1.95.0-x86_64-unknown-linux-gnu.tar.xz"
stage="$(mktemp -d "$r/extract-XXXX")"
trap 'rm -rf "$stage"' EXIT
extract_data "$r/rustc-1.95.0-x86_64-unknown-linux-gnu.tar.xz" "$stage"
extract_data "$r/rust-std-1.95.0-x86_64-unknown-linux-gnu.tar.xz" "$stage"
cp -a "$stage/rustc-1.95.0-x86_64-unknown-linux-gnu/rustc/." "$r/sysroot/"
cp -a "$stage/rust-std-1.95.0-x86_64-unknown-linux-gnu/rust-std-x86_64-unknown-linux-gnu/." "$r/sysroot/"
verify bff349e72704ff70bc08a234a3847338e797065bbedde5e556808bc87b7bf7c6 "$r/sysroot/bin/rustc"
export PATH="$b/install:$r/sysroot/bin:$d/sysroot/usr/lib/llvm-19/bin:$PATH"
export LD_LIBRARY_PATH="$d/sysroot/usr/lib/x86_64-linux-gnu:$d/sysroot/usr/lib/llvm-19/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
blood --version
clang --version
ld.lld --version
rustc --version
(
 mkdir "$stage/smoke";cd "$stage/smoke"
 printf '#include <stdio.h>\nint main(){puts("verified local clang/lld");return 0;}\n' > test.c
 clang -fuse-ld=lld test.c -o smoke-c; ./smoke-c
 printf 'fn main(){assert_eq!(40+2,42);println!("Rust 1.95 smoke ok")}' > smoke.rs
 rustc --edition 2024 smoke.rs -o smoke-rust; ./smoke-rust
 cat > package.blood <<'EOF'
Package {name:"blood_toolchain_smoke",src:".",caps:[],toolchain:"0.0.22"}
EOF
 cat > smoke.blood <<'EOF'
namespace blood.toolchain_smoke
test "recovered verified toolchain actual arithmetic"{assert 40u64+2u64==42}
EOF
 blood check; blood test --engine vm; blood test --engine native --release
)
printf 'Toolchain recovered. Export PATH and LD_LIBRARY_PATH from these local directories.\n'
