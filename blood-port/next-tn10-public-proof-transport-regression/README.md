# Independent one-shot TN10 proof transport adversarial regression

North Star: a Blood Kaspa node that independently syncs and validates TN10. This test verifies the new native one-shot proof transport's rejection behavior and state immutability. The test operates **only** on a synthetic numeric endpoint assigned as a /32 alias of the loopback device in a fresh local user/network/PID namespace. No public address is actually contacted; no DNS, wallet, private key, signing, funds, mining, or real state import occurs. The approved CLI flag here is only a local test fixture argument, not a user's approval to contact any public peer.

## Isolation proof

The helper refuses unless PID=1 in a new network namespace. It asserts only `lo`, empty IPv4 main route table, only IPv6 `::1` and kernel reject/default placeholders on lo, then configures `11.4.5.6/32` with scoped ioctl calls in that namespace. It verifies exact alias IP/mask and /32 host LOCAL routing via kernel proc files, and a bind to its exact port 16211, without any host namespace modifications. It repeats the checks after each case. No external route, interface or inherited proxy/config credential is available. The alias is an inert synthetic test endpoint in this scope, not an invitation to run the command against its ordinary public address. Do not run the client outside this isolation.

## Cases

The shared native executable and shared independently built synthetic fixture are reused as-is; no duplicate compilation. A genuine persisted 24-row TN10 capture and earlier 19-row coherent generation are copied for QA. The original files are sealed and checked after every case. The exact protobuf locator is independently constructed with pinned protoc. Explicitly invalid settings must refuse with no TCP accept and no loopback packet/byte counter changes. A native fixture advertises its real replay profile, not an official daemon, plus distinct wrong-network/version cases; none may reach the application proof request. An independent raw TCP server stalls the handshake; a second tiny H2/gRPC server sends the same partial record declaration on either side of the 1 MiB bound, without ever sending a peer identity or a proof response. This checks actual pre-authentication deadline and per-message declaration handling, **not** full post-handshake aggregate proof byte enforcement. Prior integrated `receive_budgeted` tests separately cover that aggregate proof limit.

## Reproduce

Use the actual shared native opt-in client and synthetic fixture, pinned/hydrated reference source tree, earlier and latest persisted capture directories, and a fresh output location:

```sh
outer="$(readlink /proc/self/ns/net)"
PYTHONDONTWRITEBYTECODE=1 unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 verify.py /path/to/node /path/to/synthetic-fixture \
    /path/to/hydrated/pinned/source /path/to/old /path/to/latest \
    /scratch/new-work /scratch/receipt.json --outer "$outer" \
    --protoc /path/to/protoc --fixture-command serve-synthetic-fixture
```

The isolated helper, fixture bind preflight, and final combined native runtime regression all executed successfully. An ordinary public testnet connection, actual valid current proof and independent state validation remain separate necessary milestones.

### Independent H2 fixture calibration

Before the new runtime linked, the same raw H2 harness was executed against the prior independently compiled literal-loopback Blood proof client with a 3000ms timeout and 1 MiB message cap. Both cases received and parsed the same valid H2/HPACK response headers. Actual result: the under-cap incomplete length16 declaration timed out in 3010ms; the 1,048,577-byte declaration refused Handshake in 17ms, before any proof application request. This controls for malformed H2 headers and proves the test is attacking the record-length boundary. This is supplemental calibration; the real opt-in run is below. See `raw-h2-calibration.json`; reproduced with `calibrate.py` in the same isolated namespace.

### Final actual shared native opt-in runtime verification

**27/27 adversarial cases passed** against the shared compiled native opt-in executable. 21 invalid-configuration/authority cases refused before any loopback packet, byte or TCP accept, including opt-in, method mode, hostname, noncanonical/mapped/private/link-local/wrong endpoint, mainnet/wrong port, altered or malformed allowlist and independent pin, stale generation, wrong roster/locator/lookahead. Three actual native fixture interactions connected once and sent no proof application requests; the ordinary replay identity and independently altered network and v10 version all failed Handshake. A raw TCP stall failed Timeout (21.224 seconds total process wall time including local preflight); a valid H2 stream with an incomplete 16-byte gRPC record failed Timeout (20.635 seconds including preflight); identical H2 with a 1,048,577-byte declared record refused Handshake in 363 ms without waiting for body. All actual connections respected the 20-second transport budget plus 1-second scheduling margin measured from accept, and no automatic reconnect or exact proof frame occurred. These are pre-authentication bounds; full aggregate proof-byte validation is still the separate pinned receive-budget path. All 99 original state files, all 70 copied state files, and the exact locator/roster/allowlist remained unchanged; no extra files appeared in the copied state directory. No actual external connection, ordinary current proof validation, sync or import. See the exact native binary and fixture hashes, measured timings, per-case refusal/output, and isolation proof in `VERIFICATION.json` and `verification.log`.
