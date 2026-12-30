# Declared-first-parent coinbase ordinal-zero entry content

Additive source-only successor to #268 V3 d500af7f27d28053f887d0d6caa6b345d92475a3.
Preserves all 35 previous files and source owners. Two new Blood files in the
existing qualified-headerbound namespace; no changed manifests or dependencies.

The existing declared-first-parent coinbase content projection validates its
local relation/content and returns a Diff. The new wrapper retains the exact
typed tx0 ID and one original 36-byte ordinal-zero entry independently of
output count, plus the unchanged Diff. It does not certify selected-parent
membership, prior full validation, full group, reward, accepted state, an
original physical generation or current authority. The original selected
replay gate is still PriorFullValidationUnavailable.

Three diagnostic tests are defined and UNRUN; the empty-output unit variant
is neither a newly bound body nor an accepted source. No stage, compiler,
runtime, public peer, current-state operation or merge. Genuine selected
parent membership, actual prior validation, full source order/acceptance,
physical issuer and qualified runtime remain held.
