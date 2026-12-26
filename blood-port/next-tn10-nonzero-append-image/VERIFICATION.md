# Image verification

Package `kaspa_nonzero_append_image`. Blood 0.0.22 at `C:\Users\mrzek\.blood-0.0.22\bin\blood.exe`. These are the selected-chain snapshots, their KBBREDO1 objects, the seven changed state-shard objects, and the fifty-seven unchanged revision-0 shard objects. They are not a disk commit and they do not raise the parity score.

Environment: `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. Working directory: `blood-port/next-tn10-nonzero-append-image`.

```
blood test --engine vm
listed=0 picked=81 executed=77 passed=77 failed=0 skipped=0 refused=4
```

Exit code 2. The two cold temp-dir tests and the store-name stage are refused because host effects require native execution. The map batch replay is refused because the VM byte cap is spent. The other seventy-seven tests passed, including the manifest binding check, the journal open, and the shard batch replay. The manifest binding check sums the row 691 shard counts to 1164, and each changed count moves by that journal's removes and adds. The before-image row count matches the parent descriptor, and the after-image row count matches the child descriptor. That binding check also names the row 691 block id `b221a50c…`, utxo root `e43a9b9d…`, and declared sequence `3ad961c6…`, and the row 695 block id `c490e188…`, utxo root `bc200127…`, and declared sequence `ca6d9bba…`. Those sequence bytes are not authenticated. That binding check also requires the last 32 bytes of each manifest to be the SHA-256 of the first 3104 bytes.

```
blood check
ok: check
```

```
blood lint
ok: 0 lint findings
```

Native engine, with `vcvars64.bat` and `BLOOD_CC=C:\Program Files\LLVM\bin\clang.exe`:

```
blood test --engine native
ok listed=0 picked=81 executed=81 passed=81 failed=0 skipped=0 refused=0
```

Native pass count: 81 passed, 0 failed. One test writes the two map objects and seven changed shard objects into a temp directory and reads them back. Another writes all 64 shard objects into one temp directory, reads each file back, and checks SHA-256 and length against the `child_shards()` entries. The store-name stage writes both map objects, all 64 shard objects, the row 691 manifest `2ebb13b4…`, and the row 695 manifest `fa3581e4…` into that same directory, reads them with the nofollow reader, and refuses `reorg-active.marker`. The journal tests open a revision-0 shard with no frame and the seven changed shards with one frame from revision 0 to revision 1. Those seven journals remove 4 rows and add 12. The staged read-back totals the same. Replaying those batches reproduces the revision-1 images. Replaying the map batches reproduces the revision-2 images. The store-name stage also replays the nofollow read-back of both map objects, all fifty-seven revision-0 shards, and all seven changed shards. That read-back is 33498 bytes for the forward object and 33393 bytes for the reverse object. Each revision-0 replay parses as a complete row image and has the child descriptor's row count. The forward replay has 236 rows, the reverse replay has 235, and each changed shard replay has the child descriptor's row count. Each of those staged objects has one frame, and the frame's removes and adds account for the replayed row count. Parsing the forward replay finds exactly one highest key, byte 22, holding 234, plus chain indexes 0 through 234 once each. Index 233 carries the row 691 block id, and index 234 carries the row 695 block id. Each of those ids appears once. The row 695 id is absent from the staged before-image. Each reverse key carries the hash stored at that same index. The staged before-image is revision 1 with highest 233, and indexes 0 through 233 match the replay. Index 234 is only in the replay. The reverse before-image is revision 1, and each of its 234 hashes matches that forward before-image. The reverse replay keeps those hashes and adds index 234 with the forward replay hash. The forward replay drops only the highest row holding 233, and adds the highest row holding 234 plus chain index 234. The reverse replay keeps every before-image row and adds only index 234. For every changed shard, the staged before-image and the replay differ by that frame's removes and adds. The WAL frame lists those exact rows. The staged forward and reverse map frames list their differing rows the same way. The manifests read back from that directory start with `KBBIDX64`, link revision 1 at row 691 to revision 2 at row 695, and the seven changed shard descriptors differ. Each unchanged descriptor has the same row count in both manifests. The staged descriptor counts sum to each manifest's count field, 1164 at row 691 and 1172 at row 695. Those staged bytes name the same block ids, utxo roots, and declared sequence fields. The sequence bytes are not authenticated. The last 32 bytes of each staged manifest are the SHA-256 of its first 3104 bytes. The same stage writes the seven parent revision-0 shard objects named by the row 691 manifest, and replaying each one returns the before-image of the child object. Those parsed rows match the parent descriptor count and the child before-image rows. Each staged shard file has the byte length named by the manifest descriptor that points at it. The fifty-seven unchanged files match both descriptors. Every staged shard row key is 34 bytes, starts with byte 27, and its next byte selects that shard when shifted right by 2. Every staged shard value is 28 bytes longer than the script length stored at byte 10. Its coinbase flag is 0 or 1, and its last byte is 0. Every staged shard image lists its keys in strictly increasing bytewise order. Every staged shard script is the same 34 bytes, `20faf635b55a0dfd8344370b504d282c8dbdf585b0a77ac04cec49229f39a7aa89ac`. Every staged shard value stores a non-zero amount and version 0. Every staged shard DAA field, the eight bytes after that script, is from 36 through 694. Lint findings: none.
