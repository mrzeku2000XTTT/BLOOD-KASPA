# Native integrated IBD header diagnostic verification

Blood 0.0.22 and pinned Rusty Kaspa v2.3.0. Exact integrated source ledger
`6558465cfdcfa4932d756077debcb0336828e5e5cfe0a0ad45bb7315752f5f3b`
independently reproduced. Native acquisition/front-end check and lint
both clean. Release native build 169.44s, peak child RSS 1,400,604 KiB.

## Genuine reference path

Actual official Testnet 10 fresh configured-genesis reference in a
separate lo-only user/network/PID namespace. The actual outbound
RequestIBDChainBlockLocator and equal-origin RequestHeaders bytes
match independent official protoc schema; the actual inbound
IbdChainBlockLocator and empty DoneHeaders bytes match genuine earlier
recorded wire SHA-256 pins. Exactly sealed configured-genesis known
status, no archived current candidate promoted. No header chunks/acks,
body/anticone/proof/trusted/application follow-ons. Re-opened the same
current source/lifecycle/generation/target/candidate authority after
actual transport; 70 state files unchanged. Reference wire and native
receipt in `verified-reference.json`.

## Distinct reconstructed archived range

The native executable replays the source-pinned reconstructed six-frame
protocol bundle `0f25743596fb9ff799a58532d513a218b09447aacd60350207b7d23dfedaffe9`
from exact original canonical archived stable TN10 headers already in
the active current 24-row source: low 6d957179…, a c4fd2298…, b a2151989…,
c 100484c5…. Exact two nonempty chunks, two mandatory blank credits,
and matching terminal range. Independently checked canonical BlockHash,
source-recomputed declared-target proof and direct single-parent
consecutive DAA/blue-score path. All three incoming headers and the
range start remain locally unauthenticated; candidate still has
NeedCompletePeerProof and no ordinary sync/body/state import authority.
All 11 native reviews/refusals passed, each with all 70 source state
files identical. See `verified-archive-range.json`. This is a real
source-bound replay, NOT observed peer traffic.

Independent profile QA additionally examined genuine exact same H2
stream and post-terminal stale-generation refusal, plus a separate
broader offline source-bound regression, reported in its own package.

## Previous capabilities preserved

Same final native executable executed prior exact official localhost
proof+trusted diagnostic and controlled-address opt-in single-proof
reference tests in separate no-route namespaces, still refusing current
proof/trusted history when only configured genesis is provided. Prior
public proof-only and trusted source files remain byte-identical.
See `verified-preserved-trusted.json` and
`verified-preserved-optin.json`.

None of these results establishes authenticated current Testnet 10
history, consensus application, independent synchronization, or public
peer contact. Historical archive recovery and trusted structural
transcripts are separately pinned diagnostic scopes, not current authority.
