# Actual first offline guard compiler refusal + one typed fixture correction

**One actual isolated type-check attempt was executed and stopped on the first refusal. This is not a passing build. Lint, privacy probes, VM, native and any current proof/authority all remain unrun/false. No retry was initiated.** Prior frozen 34-source exact stage ledger `022c6e3a…` reverified unchanged. Pinned Blood 0.0.22 and native Clang 19 version lanes passed, exact new source check refused one test definition. Kernel hard 256MiB tmpfs confirmed, old source/cache mounts read-only, isolated lo-only network namespace, peak 30,990,336B. Total 1.537s then stopped; no source, existing database or cache mutation. Actual outer log is retained beside prior runner package; the exact extracted receipt and SHA pin are recorded here.

Compiler diagnostic: `guard_tests.blood:112:17` on `for bad in [[],singleton,duplicate,zero]` — empty array has no element type. Single explicit test-fixture-only correction:

```blood
let empty:Vec<u8>=[]
for bad in [empty,singleton,duplicate,zero]{
```

Nested type inferred from the named explicitly typed empty vector. No production guard, transport, proof bounds, source dependency, native policy, capability, public connection, live constructor or current authority changed. This correction is proposed only, not yet compiled. Corrected exact map remains 34 source files /130,683 bytes, same 26 tests, ledger `0511a0c43aaca6bcfe494e63244435f9f6924c59c32b980f82ecd3422bf6086d`. `prepare_fixed.py` verifies old frozen source manifest then applies only that exact line replacement in memory, reproduces fixed ledger. No stage allocated.

Future **separately root-authorized** serial lane can reuse same exact capped runner with this one test correction:

```sh
W="$PWD"
CAP="$(mktemp -d /tmp/tn10-guard-XXXXXX)"
OUTER="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
 sh "$W/future-tn10-guard-check-refusal-05/package/launch_fixed.sh" "$W" "$CAP" "$OUTER" all 600
```

This is not a command to execute now. Existing verified isolation/source pins, stop-first-failure, no retry, no old cache/source writes, hard cap and actual result distinctions unchanged.
