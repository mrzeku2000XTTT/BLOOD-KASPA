# TN14 profile → peer version → range-request evidence (offline)

This opt-in lab is for Rusty Kaspa v2.3.0-tn14.1, not the stable TN10 node. It changes no daemon, storage, live dispatcher or config. Three unchanged Blood source components from [Ivy’s branch](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/tree/818eb9649cc0dc71d8e9050e855743b766375039) compose with main's existing header parser and peer handshake. Every pinned runtime/fixture input in inputs.json is checked before a run.

The launcher accepts a sealed TN14 profile and decodes peer Version bytes. TN14 offers 12 or higher select 12. TN14 offers 10/11 and TN10 peers offering 12 cannot start this v12 range. Refused user-agent policy, wrong pruning point and bad local IP context also have cases. The genesis identity is derived from the full 182-byte header preimage. Projected keys are ordered by the four little-endian index bytes, so for the same transaction 256 precedes 1.

The synthetic canonical protobuf envelopes were generated from [official e14645cb](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff): P2P messages.proto SHA256 22b10b6ff053115227c074e54b6252206d1f14b2d588e80fdeaa17d2099adf5c; p2p.proto SHA256 eacba20db133db5fa9aabb2037d604b54c874fa68c210c8b8868dd3e69eae2fb. The expected pruning point is a synthetic control, not an authentic network checkpoint.

This is evidence inspection only. No completed handshake, peer authentication, raw field-25 records, coverage of all ranges, root comparison, import, or sync. The range rejects import even when the evidence cursor finishes.

Reproduce from repo root with Blood 0.0.22 and its native C toolchain:

    python3 blood-port/tn14-offline-range-dispatch/test.py --expect-repo . --blood /absolute/path/to/blood

On Linux a fresh network-disabled namespace can wrap the whole command with: unshare --user --map-root-user --net --pid --fork --kill-child=KILL. VM and native release each run ten composed cases. No sockets, private keys, signatures, payments or persistent application state.
