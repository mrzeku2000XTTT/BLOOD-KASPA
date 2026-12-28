# BK005 genuine elapsed deadline observation — unexecuted proposal

**No build, socket, elapsed test or clock manipulation is authorized here.**
Assignment BK-IVY-RECONCILE-005; architect #138 comments 8140757968 /
8140772513 authorize source-only work. Exact #143 prior head
15b0559d9adaf61dab7cd998f84fc6442b7655fa; main reviewed
d6e6547431d3c49d009d0f05ce8fae71d0d38229. Frozen provider after final
deadline patch SHA256 6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac.

## What would count as actual proof

The unchanged 1,170,000,000,000 ns cap (19m30s) is a local provider-wide
elapsed service policy. It differs from the 90,000,000,000 ns per-reader
slot timeout. A correct genuine global-expiry result must stop the provider
even while an authorized reader is healthy (own age strictly under90s).
It is intentionally not the reader-failure isolation outcome. No existing
source is modified by this specification.

Use the original finite local archive (13 total physical accepts maximum,
2 active, no current authority) and exact existing independently verified
state/fixture inputs. Preserve all frozen parent ledgers and previous
receipts. If separately approved, run once in the existing isolated
user/network/PID namespaces, interfaces loopback only, with a bounded outer
watchdog and owned-child cleanup. No public peers, production authority,
FD exhaustion, altered clock, fake elapsed, shortened timing cap,
extra daemon, duplicate full BK003/BK004 runs or repeated long retry.

## Timing schedule, only after explicit review/authorization

A real deadline run is long; this is deliberately retained unexecuted.
Use local monotonic timestamps from provider READY / actual run-start
observations, rather than sleep totals guessed from wall time. Schedule
a serial finite roster with generous margins to the two existing deadlines.
One suggested roster is 12 bounded filler connections with approximately
15s active and 80s empty between starts (95s cadence). Each performs only
the existing authorized local handshake/Pong, no archive requests, is
deliberately closed while idle, and has an explicit measured terminal
receipt; no 90s slot expiry. The ten-second listener margin avoids the
fragile near-90s empty waits. Each filler is counted once. These are
lifecycle accounting fillers, not twelve new protocol feature proofs.
They should use bounded own-input local clients and close, with no busy
wait. If timing or accounting deviates, abort safely, do not rerun until
reviewed. Absolute start offsets in seconds:

| Filler index | Target start | Target close | Maximum next empty wait |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 15 | 80 |
| 1 | 95 | 110 | 80 |
| 2 | 190 | 205 | 80 |
| 3 | 285 | 300 | 80 |
| 4 | 380 | 395 | 80 |
| 5 | 475 | 490 | 80 |
| 6 | 570 | 585 | 80 |
| 7 | 665 | 680 | 80 |
| 8 | 760 | 775 | 80 |
| 9 | 855 | 870 | 80 |
| 10 | 950 | 965 | 80 |
| 11 | 1045 | 1060 | 80 |

At target elapsed 1,140s start index 12 (13th physical accept), a valid
configured reader with existing allowed v10/v11 and identity. Use a tested
bounded client barrier after the normal handshake and genuine canonical
locator pair with exact known reply digest. Do not half-close or complete
the archive acquisition. Confirm READY and actual response before cap.
At genuine cap, own slot age approximately30s, comfortably under90s and
within existing60s client call /45s barrier budgets if the barrier is
armed after the genuine response. Preflight independently confirms that
actual setup/dial/processing leaves sufficient margin. These are target
times, not a substituted clock or simulated proof.

## Observability and false-success controls

A narrow separately reviewed diagnostic trace in the original owner's
actual global guard can emit sanitized reason=global-deadline, monotonic
runAgeNs, active slot count and healthy slot age, before the same return2
branch. No new debug option or production clock override. A trace variant
would be its own source-only patch, reviewed before any build. This
specification does not add that code. Without the trace, independently
recorded real monotonic elapsed + absence of individual deadline marker
+ exact return2 are weaker evidence and must be labelled.

Verify:
- one owned provider in the existing isolated namespace; actual READY and
  valid receiver response before owner cutoff; exact provider run age >=
  1,170,000,000,000 ns, healthy active slot age <90,000,000,000 ns;
- global return2 and owned defer cleanup; no false final completed marker
  or successful exit, no complete reader receipt /146-frame acquisition;
  held reader sees EOF/error/incomplete rather than valid final OK;
- the canonical prefix response is separately identified but is not a
  complete archive receipt; any retry requires a new explicitly launched
  provider after re-verifying the same state, not continued old service;
- all 8 proof +35 state files unchanged exactly, original archived fixture
  and guards unchanged, public/current/transmit authority false;
- all explicitly spawned children are closed and reaped in finally,
  no kill-by-name or unrelated processes, outer watchdog may clean up only
  owned child group after approved finite time.
- synchronous filesystem/log/close/deferred cleanup and OS scheduling can
  overrun. Guard means success gated by observed monotonic age, never a
  claim of strict physical process wall preemption.

## Evidence status

Unexecuted. The separate pure Blood numeric model contains only explicit
integer inputs and tests, no Clock or owned sockets. A future approved
compile/test establishes those model outcomes, not an elapsed global
shutdown. The earlier genuine90s slot timeout is a different result.
No further scope claims without actual evidence and explicit approval.
