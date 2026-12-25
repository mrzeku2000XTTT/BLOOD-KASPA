# Verification

Independent Python generator checked exact original header identities, canonical
SHA256 checkpoint values over sorted actual typed original UTXO records, five
forward/inverse/equal-root/branch diff receipts and complete selected history.
Expected values derive from prior independent actual archive context/row
reference receipts, not Blood results. Exact original source bytes are copied
from earlier generated fixture only, not any tests or output seam.

- Blood check PASS
- VM 2/2 (same-outpoint changed DAA remove+add/inverse, missing prefix)
- Native dev 3/3, full 320-row sealed actual archive replay and node history
- Native release 3/3, same actual proof
- Lint 0 findings

Native verified all 321 block identities/headers/body metadata with complete
state snapshots 0,211..320. Read-only query and final checkpoint root rebuild
422 exact records. Row210 root known from original verified header but typed
snapshot explicitly unavailable. Exact fork diff 211→212 removes5/adds7
including 5 changed same-outpoint DAA records, inverse verified. Equal root
216→217 diff zero but different block-bound SHA receipt. Row316→320 and
row318→320 both remove3/add8, same state transition contents, distinct
direction/identity-bound receipts. Beyond per-side cap, 0→320 fails closed.

Source SHA256 179d322ac5b6efa73d019f1795c5b1c8f2bdda3de9e5afacea0f2fbf7d7dfec2.
Fixture manifest SHA256 45bcf76aa0a73d1a57d622595c8015d19441fc94107bba9565c9028ebbec9c93.
