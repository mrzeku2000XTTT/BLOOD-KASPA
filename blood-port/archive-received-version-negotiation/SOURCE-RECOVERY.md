# Recover accepted PR119 exact source stages (not BK003 native test)

This is a practical rerun method for BK-IVY-RECONCILE-003 based on exact accepted source stage from PR119. It does not claim a previous unpublished package was recovered, or that the new native build passed.

Read-only public source references:

- Blood-Kaspa main `bda343b8aff0240ca8945ed540eaceb6bd1d2868` (6,428 tracked files).
- Rusty Kaspa pinned `2607c4629fe3eddad4e957247c6955358fc96e04` (1,323 tracked files).

In empty disposable directories, fetch those exact revisions from their public Git repositories, verify `git rev-parse HEAD HEAD^{tree}`, and run:

```sh
python3 -B restore_source_stages.py --blood /absolute/disposable/BLOOD-KASPA --rust /absolute/disposable/rusty-kaspa --out /absolute/new-empty-output
```

The helper invokes the accepted package's unmodified `stage.py`; never use a live node data directory. It requires Python 3, git, patch, ordinary local files, the two exact clean revisions. It copies tracked inputs only, excludes Git metadata/untracked or externally produced fixtures, creates no network sessions, and does not compile or execute any native program.

The original staging was actually run on these two revisions. Both independent maps matched exactly: 385 provider/producer and 390 requester entries. The published manifests are `b67b44055976a2d5080ae3ffb142a49ae159015c357b92a8c26b53a76fed4cb4` and `518efecee52a8535e5a6d2b1ef3791e542989e4a178f478c6a68be50b2f02ca1`. Original stage checked 22 direct and 17 locator pins. Source-only; no new progress score.

For the follow-up native run, use independent verified Blood 0.0.22, supported LLVM/Clang 19 and original protoc 3.13.0. Copy those source stages into distinct fresh build roots. The new BK003 patch must be validated separately against the exact base; preserve all previously accepted ordinary/generic/Antipast caps and consensus/current authority guards. The isolated fixture worker uses existing `historical-transaction-replay-later/materialize.py`, which must restore the exact 22,321,689-byte public historical source receipt SHA-256 `4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec` before relying on original generators. Use the unchanged accepted PR119 instructions for fixture generation. No synthetic replacement, no real funds/current-state database, no public network peers.

Native/compiler and fixture evidence are separate tasks and must be reported independently. This source recovery does not pass a socket test or confer authority.
