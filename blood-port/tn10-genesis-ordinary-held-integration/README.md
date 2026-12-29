# TN10 local genesis → held ordinary child integration (source-only)
A single additive Blood integration package; **uncompiled and unrun**. It joins the local genesis-only graph lifecycle, path-bound checked reopen, private native anchor, original-rule candidate inspection, held first-child graph/reachability group, and whole-group precommit schema. Existing canonical Blood files and prior verified test evidence remain byte-identical. It is not a node release, public synchronization, or ordinary admission implementation.

## Source staging
The focused 172-source workspace is reconstructible from the exact public checkout alone (see CANONICAL-REMOTE-CHECK.json). No external artifacts, private captures, compiler, network or subprocess are used by the staging script.
```
python3 -B stage_overlay.py --repo /path/to/BLOOD-KASPA --variant focused --verify-all-canonical --out /new/source-stage
```
Omit `--out` to verify without producing a directory. The two full configured overlays require the caller's existing exact source-only PR154 base, with the whole old ledger verified before any output; do not substitute a similar workspace:
```
python3 -B stage_overlay.py --repo /path/to/BLOOD-KASPA --variant full-pure --base-stage /path/to/exact-pr154-pure-sources
python3 -B stage_overlay.py --repo /path/to/BLOOD-KASPA --variant full-native --base-stage /path/to/exact-pr154-native-sources
```
Only explicit new stage paths may be written. The 146 canonical source pins, packet files, predecessor ledgers and output ledgers are verified exactly. The source fixtures derived by the script are existing public fixed test preimages, not newly generated evidence and not a valid ordinary child.

## Integrated boundary
- Startup lab owns the local graph marker; native anchor sees freshly checked same-owner snapshots, not caller-controlled paths, copied views or historical reports. The private local lifecycle handles explicit dirty recovery and checked close.
- Ordinary inspection calls the existing fixed proof/isolation guard before parent lookup on the healthy owner path. Parent status, graph, work and window observations are read-only and narrowly genesis-only. Native holder availability is a separate refusal.
- The held group composes source-derived GHOSTDAG/reachability/HST and graph window observations. The prospective group is compared as one semantic unit. It grants no write or permit.
- Precommit requires 13 actual absent write keys, one exact prior HST, and a separate enrolled legacy header absence at 0x08. The latter is **not** a fifteenth write. Original physical records, a common generation and legacy fallback coverage remain unavailable; the gate stays `MissingCommonPhysicalOwner`.
- No CLI/public handler, ordinary dispatch, real peer, current admission, status write, block import or transaction broadcast is enabled.

See VALIDATION.md for the next independently qualified verification lane. SOURCE-MAP.json and STAGE-DELTA.json are the exact assembly and scope; ORIGINAL-SOURCE-PINS.json is the immutable source-reference inventory, not evidence of running original Rust.
