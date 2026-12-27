# Actual both clean compiler gates, exact first private-name denial and matcher correction

Fifth single authorized isolated run (same exact 38-source ledger bdb8906c…, independent fresh cache for each workspace inside one hard256MiB tmpfs) passed both rootless library and separate disabled executable actual checks and actual lints, **zero findings each**. External legitimate pure public decoder lookup probe also passed. Then compiler rejected cross-package reference to the private Guard type: exact [load] rejected unbound_name: kaspa.captureguard.Guard (guardprivacy/probe.blood) at guardprivacy/probe.blood:2:16. This is actual inaccessible type evidence: earlier public probe resolved same package legitimately. Runner's old diagnostic whitelist did not recognize Blood's load-time unbound_name form, so stopped at this negative even though symbol was denied. No complete privacy suite passed and no remaining probes, VM, native, or standalone disabled binary executed.

Exact first refusal bytes/hash retained (1a3a7f6399754ad9ae4df121bc9d1f784ec17c31ba3f1cd34d31dc24df24641f). Actual fifth receipt includes both zero-lint lanes, external positive, exact private Guard denial, stop reason and resource facts. Peak156,606,464 bytes, kernel cap256MiB, elapsed3.053s, readonly original mounts/lo-only isolated net namespace, unchanged exact source stage. No source change, no endpoint/public traffic, no Net/Fs activation or current authority.

Single **runner-only** correction to diagnostic matcher: preserve existing exact-symbol expected diagnostic checks, add exact [load] rejected unbound_name only for five explicitly listed private names/probe cases. Require return code1, one matching rejected diagnostic line, exact expected fully qualified symbol (or exact specific short same-namespace name), exact guardprivacy/probe.blood source location, no additional unrelated error/warning/rejected headers. No generic unbound match, no matching solely on source text, no accept exit0/2, no move-probe exemption. Static AST extraction tested actual captured diagnostic and 22 additional synthetic diagnostic controls, 23 total comparisons passed; no other private compiler results inferred. No source-stage/probe-body/guard/disabled main changes, both workspace source pins exact.

Future separately root-authorized one attempt:
```sh
W="$PWD"; CAP="$(mktemp -d /tmp/tn10-guard-XXXXXX)"; OUTER="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
 sh "$W/future-tn10-guard-private-diagnostic-10/package/launch_private_diag_fixed.sh" "$W" "$CAP" "$OUTER" all 600
```
Same hard256MiB and stop220MiB, readonly source/parent/shared, no public connection, no retries or escalation/deletion. Both prior clean compile gates independently re-run, all remaining negative/VM/native and disabled actual exit3 only if preceding gates pass within limits. No retry now.
