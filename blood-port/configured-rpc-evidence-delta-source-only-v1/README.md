# Evidence39 joint RPC verifier delta (source only)

BK-GROK-032 adds stream checks for the frozen PR 233 contract. It does not edit that contract, PR 229, evidence39/verify.py, or runner41/run_once.py.

Pins: evidence39 `verify.py` `450782e1bdb45e0dfe14c84c79a849b409fa1f7f43a5c16e3f744b70b4d47aef`, runner41 `run_once.py` `2271de78b4a104f0547654e597d687ba724d3756aacf84c4f873a5f8aee73633`, PR 229 `d1bdb714f81842eff8a8a060a895dd5f7da19414`, PR 233 `5d9d027b863d5328885d1c752274ea762a847b53`. `FROZEN-CONTRACT.json` is the byte-identical PR 233 contract, SHA `7296c7985e0def26e8bce5993ded3e52ddfce210512754a39162d4bb20c19fb1`. It is not a new contract.

`joint_streams.py` checks an active stream of 15 request/response frames and then one grpc-status 0. The first 14 responses are exact. Frame 15 is refused as pinned bytes and is passed to the caller-supplied `dual.inspect_peer`. The post-peer stream is 12 exact frames and then one status 0. The retained pre-peer case is two exact replies and then status 12 on the 1102 request. The other terminal cases are zero frames and one status, matched to the frozen request bytes. Call 17 is status 8.

R1: all 36 encounters use exactly two slots. Each of the 6 pre-peer terminals is followed by the ordinary active receipt, 13 fixed prior responses plus a decoded roster. Each of the 11 active terminals is followed by the ordinary empty-roster receipt. The peer-first encounter is the 15-frame stream and then the 12-frame stream. A query receipt binds pid, frames, digest, and the request, headers, and response bytes. The status is one separate header field. Curl dump line order is not trailer arrival time. Observations must show the slot transition, matched Pong, unchanged checkpoint, and NODE CLOSED. Old 35 and 12 preflight checks run only on supplied observations; a missing observation is HOLD, not a plan pass.

`attach()` is the conditional check. `ATTACH.diff` is not applied and is not a launcher. `launch()` refuses. No fixture retrieval, compiler, stage, or live route. Tests are UNRUN. Runtime is HOLD.
