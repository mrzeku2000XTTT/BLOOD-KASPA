# Native Blood historical replay executable

This offline Linux x86-64 laboratory runs the **actual** public archived
ordinary-transaction replay from `archive-ordinary-boundary`, including
its 212-row canonical source prefix, state reconstruction, signature,
reward and sequencing checks. It prints computed commitments and fee.
The source contains no wallet or networking capability; it is **not**
a synced node. The original custom Devnet reference archive deliberately
skips proof-of-work, so this cannot be used for live admission.

Install the pinned Blood 0.0.22 compiler and its supported native
toolchain, then from a checkout run:

```sh
bash blood-port/archive-replay-cli/build.sh /absolute/path/blood-archive-lab
/absolute/path/blood-archive-lab --help
/absolute/path/blood-archive-lab --offline-lab replay-first-spend
python3 blood-port/archive-replay-cli/smoke.py /absolute/path/blood-archive-lab
```

Build stages exact existing verified dependencies in a temporary directory
and uses the original public fixture lines without compiled-in expected
answers. The independent smoke script checks the actual native command's
output against the original archival witnesses. No Rust executable
is required for running the resulting native Blood program.
