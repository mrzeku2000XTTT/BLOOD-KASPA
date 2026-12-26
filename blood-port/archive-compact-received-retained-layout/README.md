# Actual received compact archived proof → retained GHOSTDAG/layout context

This package joins the previously isolated native same-stream archive
consumer's sealed `Review` to the existing retained archive GHOSTDAG and
numeric-window engine. In this new composition it maps the **actually received
compact proof** header pool and ordered level table into independently pinned
source rows and feeds those rows directly to the retained layout computation.
It does not substitute the source builder's roster for the received wire.
The original Custom450 archive intentionally skipped PoW and remains only a
historical reference context; no actual current authority, body execution,
physical state apply or live network activity is added.

## Exact composition

The source pin is the previously independently checked 3056-row canonical
archive. Actual complete transport point206→320 includes:

* 456 direction-tagged application events, 317 pruning + 139 ordinary;
  compact p206 proof 256 frames (471 references, 175 unique, 255 levels),
  exact compact wire pin
  `5489cb3b490e1e9a267e04ac7960715a11fb3e7c3efbfbbd125a982073b4c89a`.
* 77 raw trusted GHOSTDAG metadata records, seven full entries and 43
  header-only entries; exact actual trusted57 pin
  `56953df40c7cd028a393ef45532b43dd2ba3991c38629dd8d02ec5468af8f5f9`.
* Actual native point206 198-row UTXO commitment and typed-state digest,
  separately checked by prior pruning bundle transport phase.
* 115 ordinary headers in five actual wire chunks and 115 received full
  bodies, NOT contextually executed or accepted by this module.
  Independent actual header chunk pin
  `e37d77c565d3e041e2a4e0a0adb57d38ac526c9639385b7ef6f2de069daa8279`.

The exact actual received proof and trusted-metadata partitions are rechecked
by the existing native compact proof reader and trusted receiver against
independent byte pins and canonical header identities. The actual compact
wire pool map is compared to the sealed descriptor's source reconstruction,
then drives the prior `build_seed` and `process_actual` functions directly.
No full5000 body/state replay is needed.

Two context passes retain the crucial difference between the peer evidence
and complete reference history:

| Derived result | Peer-only retained evidence | +134 exact original ancestor rows |
|---|---:|---:|
| Reachability seed | 191 | 211 |
| Level0 metadata seed | 175 | 211 |
| Linked origin fallbacks | 4 | 0 |
| Proof score/work overrides | 7 | 0 |
| Already-known received headers | 6 | 6 |
| New GHOSTDAG matched | 109 | 109 |
| Exact first/higher parent rows | 109 | 109 |
| DAA context matched | 109 | 109 |
| Complete PMT context | 0 | 109 |
| First numeric blocker | row211 | none |

The peer-only layout and actual received ordinary headers cannot establish
complete PMT. The independently pinned original supplemental history enables
all 109 new reference header numeric contexts; it is never relabeled as
peer-only context, ordinary current admission or a local consensus-status
issuer. The prior source oracle independently pins both seed and all
derived-result digests.

## Native APIs

* `kaspa.scalable_proof.review_received_compact_layout(data,pin,compact,
  observed,trusted_frames,ibd_frames,independent_ibd)` produces an opaque
  `ReceivedLayout` from a sealed compact proof and linked trusted receiver.
  `received_layout_report` is a diagnostic copy; `received_layout_adoption`
  refuses.
* `kaspa.archive_received_layout.bind_complete_received(transport,data,
  expected_transcript)` binds the previous network `Review` to this direct
  received compact-layout gate, root-backed point snapshot, exact trusted
  bytes and ordinary body receipt counts. It returns an opaque `Review`.
  `report` is diagnostic; `current_admit` refuses.

The native test replays the exact full prior isolated native capture into its
verified transport Consumer, matches each generated outbound request to the
observed capture, and obtains its opaque terminal review. No sockets are
opened by this package. The public binding checks that exact transcript; it
does not assert that any subsequent caller freshly performed network traffic.
Reproduction does not assemble the earlier separate captures into a
substitute: the actual full capture manifest and native receipt must exist,
validate single-stream isolation metadata, exact direction/route/wire bytes
and independent transcript pins, and match prior comparison partitions.

## Reproduction

Use pinned Blood0.0.22, verified Clang/LLD native toolchain and a writable
workspace TMPDIR. The previous exact complete archive transport source/stage
manifest and previous actual capture must be available.

```sh
python generate.py
python run_tests.py /path/to/blood check
python run_tests.py /path/to/blood vm
python run_tests.py /path/to/blood native
python run_tests.py /path/to/blood privacy
```

The generator only materializes the independently verified existing source
bundle and actual capture inside a temporary test workspace. It produces no
extra public raw capture or full archive replay. No previous package source
is modified. The independent retained and complete archive captures are both
source-pinned. No external requests, mining, funds, live state import or current
proof adoption are attempted.

Verified final: full actual-capture binary SHA
`3f08c60033053c307c76753415c080857d683eee6adda6977a3f630010a24678`
(343,630 bytes regenerated from actual native capture JSON, not stored here);
full transport transcript pin
`1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249`.
Independent generator receipt matches. Both package checks and lints passed
with zero findings. VM1/1, native1/1 actual456 complete transcript with
received compact proof rosters, and three external sealed-type privacy
refusals passed. Wrong expected transcript and changed source bytes refuse.
