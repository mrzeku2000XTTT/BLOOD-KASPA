# Native daemon to existing normal intake

BK-GROK-036. Base `6d33fdb012a9e5b072afd79dcae5670e10d2bc7c`.
PR 247 stays frozen at `45966e926c7b5e1b5b709c38bd368b2141527c4d`.
PR 175 stays at `edffb9cc2e11f7834bc8b24ecd97006ba1e66e79`.

The native configured daemon entry is `serve_configured_authenticated` in
`blood-port/tn10-configured-loopback-node/app/configured_binding.blood`
(`aab681daa1c722bd3bd3b4a5e6c2eb6ad4a190ea34f9bdc6e8811eb12a3147a2`).
It calls `serve_at`. On source83 that `serve_at` handler is `peer_message`.
A matching Pong sets `pong_seen` and calls `bind_normal_local_genesis_headers`,
which stores the opaque `local_ordinary` session. Later ordinary IBD input
reaches `ordinary_ingress_status`. A complete handshake still returns
`MissingCommonPhysicalTaskOwner` and the wire status
`unimplemented read-only peer service`.

`daemon_normal_authenticated_intake` is that same intake with the sealed
local report checked first. Current admission, peer origin, physical
generation, body fetch, and an IBD task stay refused. A missing report
keeps the existing ingress status. The call-site swap in `STAGE.txt` is
unapplied. The four source83 files stay byte-identical.

Genuine public peer evidence is absent: a real peer socket and identity,
a genuine ordinary first child, authenticated pruning history, a common
physical task owner, and a qualified public scope. Those gaps are listed
in `HANDOFF.json`. No owner, peer, socket, or current state is fabricated.
Capture and witness files are not part of this composition.

Source-only. Tests are UNRUN. Runtime is HOLD. No stage, compiler,
listener, public connection, or current authority was run.
