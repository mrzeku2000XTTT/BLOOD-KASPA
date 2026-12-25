# Verification

Reference: pinned official Blood 0.0.22 (#22a8a91f), privately staged
verified Clang 19.1.7, offline source-only dependency workspace, no
verdict cache, disk-backed TMPDIR; prior packages staged unchanged,
duplicate helpers byte-checked, only temporary common dependency
manifest names/paths adapted.

Independent `python generate.py --check`: reruns all previous public
fixture checksum, original-signature and independent MuHash encoders,
then independently reconstructs exact canonical separate and combined
portable requests, physical images, WAL frame metadata/batch/CRC/nibble
encoding, service status and direction-specific review byte streams.
All fixture metadata in `fixture-manifest.json`. No Blood output used
by Python proof oracle.

Public archived source gzip SHA-256
`f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055`;
two unchanged original published Schnorr signed historical v0 transactions,
the second consumes first output, with supplementary positive storage
mass for fictional later transaction context; external source/checkpoint
authority is synthetic. No actual current-chain acceptance claim.

## Independently expected exact local review vectors

| Review | Intent bytes | Review bytes | Review digest |
|---|---:|---:|---|
| distinct first signed subrange | 1170 | 1156 | `3123c18252f9cc366bf717861578789ce73f9392b35f2af24d83688f42c2f2b7` |
| distinct second signed subrange | 1873 | 1662 | `0b9eeb7bdd453249d59eb821b88f3f8cf6b3e647fe0c06d69e0de9aefc179e94` |
| inverse second subrange | 1873 (retained original) | 1662 | `89625a0c4237ccaa062912095532b565d89323256a2eb3bc557d78e77fdd34fb` |
| combined two-signature proposal | 1775 | 1468 | `e56e12825c3ada86d07b13b466e78b7394d8576b6df8f25dd27d63051fd284de` |

Independent calculated actual physical WAL frame digests:
- First: `1beb453bebcf54b585198995d39d1628e4d0cfb0d10796ea6bca73ce1e06e3e4`
- Second: `bf213f2286e699975a16de1d2c27c8370a315e0924af5f9e88a298c83dbe6e7c`
- Inverse: `1261bf0bc9d0506623dafe9eab4755d855882d85a2ec5ab9cfab50e698db4fd2`
- Combined: `b0253e42e6eed76afb0697c440f12c439ca0bbeee7a388cdb6d352f57cf600e6`

Independently derived original/middle/final actual MuHash roots:
`5ed0f9def527670e8f06c83e629cf34a70b3beb1f2c466180221a12c11c11b54`,
`19ca221a8f9b696053c52ca6718da8f69ebd9d28b49387b96dd6ffc94bea6cca`,
`109d7191f87b214adbe8ab850a10126180b542ec8166239afd5db579cee2e4f3`.
Combine root0→root2 in one planned revision (not persisted in that
test); separately persist root0→root1→root2 in revisions 0/1/2,
inverse second restores root1 AND the first receipt at fresh revision 3.

VM coverage: independent initial exact image/root and authority,
separate expected predecessor/target/intent digest boundary refusals,
actual reconstructed canonical distinct status images and independent
review format/digest, prior actual source coinbase authority refusal.
Native uses actual positive signatures and complete private plans
(unchanged VM allocation cap already documented in prior packages).
Native combined prospective Review exact complete bytes (including
independent physical planned WAL frame digest and status). Native host
test initializes actual TempDir snapshot/WAL after exact initial approval,
reviews first distinct bounded signed intent and verifies zero mutation
before approval, refuses wrong digest/direction/missing approval with
both files unchanged, commits exact first, reopens and exact retry with
same WAL bytes, then reviews and commits separately grouped second
actual linked signature using independently anchored current state.
Reopen matches complete independent status. Separate inverse review
requires independent restoration target and explicit separate direction
and digest approval, restores first full root/receipt at new revision 3,
reopens exact, idempotent inverse retry regenerates original validated
plan and writes no further WAL bytes; stale forward commit rejects.
Another actual native host test independently supplies coherent new
intent digest and wrong successor root in both expected target and
encoded last step; chain's actual second signature/context/root checks
return the real AfterRootMismatch, not just policy claim mismatch, and
both disk files remain byte-for-byte unchanged. No live/network, keys,
signing, funds or full consensus authorization claim.

## Final run

- Independent generator `--check`: passed.
- `blood check`: passed.
- `blood test --engine vm -k "vm "`: **4/4 passed**.
- `blood test --engine native --dev --timeout 120`: **7/7 passed**.
- `blood test --engine native --release --timeout 120`: **7/7 passed**.
- `blood lint`: **0 findings**.
