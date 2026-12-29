# Archive index page geometry before copy/hash — source-only

This is a new immutable review packet for the same existing local archival
index owner. Existing canonical `archive-persistent-chain-index/index.blood`
and prior runtime receipts remain unchanged. A second explicit source form
is independently rederived from the exact prior public stage recipes, then
matched against the exact original `index/index.blood` ledger and current
draft PR182 source77 `qualified-index/index.blood` prior ledger. Never combine
these as two owners. No actual storage read, stage, target compiler or tests.

The original private decoder has a 2 MiB whole-index cap and checks the outer
checksum before page scanning. It still copied the declared page payload,
then hashed its copy, before kind-specific declared fixed row length, page
number and cumulative/previous-page controls. A malformed checksum-valid
small-count page may therefore allocate a near-2MiB duplicate payload before
the exact old refusal. This is a bounded local resource inefficiency, not an
unbounded/current-state bypass. Existing public reopen_index uses that decoder
before comparing its sealed expected bytes.

Two exact source edits: shared private page_width_ok checks declared block
(242*count), reverse (36*count), and output envelope width before copying;
all existing per-kind page number, cumulative roster and prior-page-full
requirements move before checksum/copy. For outputs the old decoder already
requires count records, each 7-byte header, key width 33..36 and value <=65596.
Thus length between count*40 and count*65639 is a conservative necessity,
not a new acceptance policy; per-record key/value decoding, exact old order,
mask, trailing-byte, digest and full-roster checks remain unchanged. Count<=32
makes all products safe; initial whole-index and page-bound checks remain.
The unchanged digest function now reads the bounded slice before explicit
cp. All invalid paths still return None from decode and existing Corrupt
from reopen_index; no new policy, user-facing error, query guard precedence,
owner, or current authority. No successful output or encoded bytes change.
Other archive page/query owners remain untouched.

The canonical old/new source SHA and the exact fully derived qualified old/new
SHA plus two prospective single-replacement full source-map digests are pinned.
Actual old complete full stage unavailable; only source-map arithmetic
was performed. compose_source.py verifies actual exact stage and ledger in
memory when provided later. All three optional pure test groups are UNRUN
and **not selected in the full maps**; they check geometry and checksum-valid
synthetic malformed local codec packets only. Existing genuine fixture
regressions and separate qualified allocation instrumentation are required
before any runtime or merge claim. Do not modify the original source/receipts
or materialize a stage in this review.
