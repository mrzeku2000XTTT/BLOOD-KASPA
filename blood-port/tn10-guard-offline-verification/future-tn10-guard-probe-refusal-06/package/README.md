# Actual revised guard type-check PASS; lint precheck harness refusal

Second authorized independent hard-capped lane ran exactly once, stopped at the first unsuccessful lane. Pinned compiler/Clang versions passed, actual corrected guard package type-check PASS `ok: check` (exact 34-source stage ledger 0511a0c4…). **Actual lint was not completed:** its workspace check reached the external-positive privacy harness and refused `service_wiring` because the harness called the disabled executable program root directly (`guardprivacy/probe.blood:2:20`). Not a guard consensus/logic failure and not a lint finding count. No privacy probe lane, VM or native tests started. Kernel hard256MiB tmpfs, peak79,654,912 bytes, total2.144s, readonly original mounts/source ledger unchanged, actual separate lo-only namespace. All actual current proof/authority/admission/writes/network false. No retry initiated.

Single harness correction only: replace the prior external baseline/first positive probe with a legitimate public pure accessor using explicit typed vector:
```blood
namespace guardprivacy
pub fn probe()->bool{let empty:Vec<u8>=[];kaspa.captureguard.decode_locator(empty).is_some()}
```
This only exercises cross-package public pure package resolution. No access to program entry, private guard/token, authority or capability. All remaining negative and move probes unchanged. Production guard, previous typed-empty fixture correction, limits, input fixtures, all 26 source test groups and all other stage files exact unchanged. Revised in-memory map 34 files /130,731B, ledger `dd3c51610d61182591b6f40aefcb625b07a0c450939b41ff12a0f6f6c0cab693`. `prepare_probe_fixed.py` verifies both prior frozen packages and rerenders just corrected external baseline plus matching first probe. No stage allocated.

Future separately approved serial lane (do not run now):
```sh
W="$PWD"; CAP="$(mktemp -d /tmp/tn10-guard-XXXXXX)"; OUTER="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
 sh "$W/future-tn10-guard-probe-refusal-06/package/launch_probe_fixed.sh" "$W" "$CAP" "$OUTER" all 600
```
Exact old capped runner reused; no network, live activation, retries, prior changes or authority claims.
