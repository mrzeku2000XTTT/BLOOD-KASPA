# Verified private-lab recorded candidate reclamation

- Native Blood0.0.22 release GC binary SHA-256
  `c27956ec3b7f66e1a4bc947aa8c8824c9685b51c72f56b414a6a76c8841853b8`
  (not shipped); exact native prior candidate writer binary from frozen
  module SHA `8a3e5452b992cb5da3af59467ade6ad61c6d6936271fb5e4287111772fd59221`.
  Strict fresh 385-file staged ledger
  `138de7496dc681fdae5b759a27c436d01ccd04634a57a2a258f7d38ada66eabd`.
- Check passed, zero lint warnings/errors (3 inherited graph style advice),
  marker/role control passes VM/native1/1; seven external compiler denials
  on sealed GC plan fields, private deletion/path helpers and absent candidate
  publication and current authority.
- 39 actual fresh local native processes in 23.153 seconds: 17 successful
  normal controls, 7 actual process SIGKILLs (5 staged prior native candidate
  writers; 2 GC processes), 15 negative refusals. Both GC kills occurred
  after completed native directory sync and before additional removal.
  Fresh native journal reopen exact after each, replay/reclaim remainder,
  empty idempotent retry and prior writer re-stage/publish exact original
  next manifest.
- Full staged successor reclaimed 28 orphan files/24,636 B, partial staged
  two actual body objects/2,254 B. Deduplicated shared-ACK plan reclaimed
  4 orphan files/19,276 B, protected exact shared committed ACK object.
  Actual 38-file prior separate-process restart copy reclaimed 6 staged
  orphan files/4,446 B, including only exact successor objects; all 38
  original candidate and nonce594 resume anchor hash preserved. Independent
  final removal-role receipt lists exact paths and byte counts. Total
  40 unreachable files / 50,612 B in four isolated lab copies.
- Negative no-change controls: stale post-publication GC, unplanned valid
  orphan object and manifest, corrupt staged object, same-byte symlink
  and hardlink target, missing/corrupt committed history, wrong explicit
  marker, different valid delta, stale active pin, >1,024-entry inventory,
  noncanonical directory symlink, explicit current mode, truncated tape.
- Actual native original 157-file source and actual separate-process
  restart38-file source all bytes and exact original Local source unchanged.
  Independently crosschecked new Network frozen actual restart receipt
  (real distinct seed/resume PIDs, seed SIGKILL, 11 persisted/97 new bodies,
  physical file hashes/nonce594 anchor) and exact private GC copy after all
  reclaim; never modified these original stores.

No external route, no new live P2P connection, no current admission/write,
no user real store operation, no concurrent lock or power-loss claim.
