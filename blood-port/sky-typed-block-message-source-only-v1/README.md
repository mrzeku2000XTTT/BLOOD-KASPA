# Typed BlockMessage bridge — source draft
Additive overlay for #256 R1 head 43fd07755c5f532d30044721da0f494e9edceb17; uses its peerheader and typed-body wire owners.
Parses BlockMessage fields, checks the requested hash, and binds typed body wire.
Uncompiled and untested. No transport caller, same-call provenance, issuer, state write, restart or live-sync proof.

Envelope adapter selects `block=2` or `ibdBlock=13` and projects its payload.
The caller must establish same-call provenance, route correlation, and lease authority.
Requires a composed #264/#256 workspace; no composed stage, compile or test is claimed.
